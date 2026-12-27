-- ============================================================================
-- sigortafiyatlandirma — Aktueryal & Yonetici KPI Gorunumleri
-- CTE ve Window Function kullanilarak PostgreSQL 16 & SQLite 3 uyumlu yazildi
-- ============================================================================

DROP VIEW IF EXISTS vw_portfolio_kpi_summary;
CREATE VIEW vw_portfolio_kpi_summary AS
WITH base AS (
    SELECT
        COUNT(*) AS policy_count,
        SUM(exposure) AS total_exposure,
        SUM(claim_count) AS total_claims,
        SUM(has_claim) AS claim_policy_count,
        SUM(claim_amount) AS total_claim_amount,
        SUM(estimated_premium) AS total_estimated_premium
    FROM fact_claims
)
SELECT
    policy_count,
    total_exposure,
    total_claims,
    claim_policy_count,
    total_claim_amount,
    total_estimated_premium,
    CAST(total_claims AS DOUBLE PRECISION) / NULLIF(total_exposure, 0.0) AS claim_frequency,
    CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_claims, 0.0) AS claim_severity,
    CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_exposure, 0.0) AS pure_premium,
    CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_estimated_premium, 0.0) AS loss_ratio
FROM base;

DROP VIEW IF EXISTS vw_region_kpi;
CREATE VIEW vw_region_kpi AS
WITH region_agg AS (
    SELECT
        r.region_key,
        r.region_code,
        r.region_name,
        r.avg_density,
        COUNT(*) AS policy_count,
        SUM(f.exposure) AS total_exposure,
        SUM(f.claim_count) AS total_claims,
        SUM(f.claim_amount) AS total_claim_amount,
        SUM(f.estimated_premium) AS total_estimated_premium
    FROM fact_claims f
    INNER JOIN dim_region r ON f.region_key = r.region_key
    GROUP BY r.region_key, r.region_code, r.region_name, r.avg_density
),
region_metrics AS (
    SELECT
        region_key,
        region_code,
        region_name,
        avg_density,
        policy_count,
        total_exposure,
        total_claims,
        total_claim_amount,
        total_estimated_premium,
        CAST(total_claims AS DOUBLE PRECISION) / NULLIF(total_exposure, 0.0) AS claim_frequency,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_claims, 0.0) AS claim_severity,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_exposure, 0.0) AS pure_premium,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_estimated_premium, 0.0) AS loss_ratio
    FROM region_agg
)
SELECT
    region_key,
    region_code,
    region_name,
    avg_density,
    policy_count,
    total_exposure,
    total_claims,
    total_claim_amount,
    total_estimated_premium,
    claim_frequency,
    claim_severity,
    pure_premium,
    loss_ratio,
    RANK() OVER (ORDER BY loss_ratio DESC) AS loss_ratio_rank,
    CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(SUM(total_claim_amount) OVER (), 0.0) AS claim_amount_share,
    CAST(total_exposure AS DOUBLE PRECISION) / NULLIF(SUM(total_exposure) OVER (), 0.0) AS exposure_share,
    loss_ratio - AVG(loss_ratio) OVER () AS loss_ratio_vs_avg
FROM region_metrics;

DROP VIEW IF EXISTS vw_monthly_kpi_trend;
CREATE VIEW vw_monthly_kpi_trend AS
WITH monthly_agg AS (
    SELECT
        d.year,
        d.month,
        d.year_month,
        COUNT(*) AS policy_count,
        SUM(f.exposure) AS total_exposure,
        SUM(f.claim_count) AS total_claims,
        SUM(f.claim_amount) AS total_claim_amount,
        SUM(f.estimated_premium) AS total_estimated_premium
    FROM fact_claims f
    INNER JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year, d.month, d.year_month
),
monthly_metrics AS (
    SELECT
        year,
        month,
        year_month,
        policy_count,
        total_exposure,
        total_claims,
        total_claim_amount,
        total_estimated_premium,
        CAST(total_claims AS DOUBLE PRECISION) / NULLIF(total_exposure, 0.0) AS claim_frequency,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_claims, 0.0) AS claim_severity,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_estimated_premium, 0.0) AS loss_ratio
    FROM monthly_agg
),
with_lag AS (
    SELECT
        year,
        month,
        year_month,
        policy_count,
        total_exposure,
        total_claims,
        total_claim_amount,
        total_estimated_premium,
        claim_frequency,
        claim_severity,
        loss_ratio,
        SUM(total_claim_amount) OVER (
            PARTITION BY year
            ORDER BY year_month
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS ytd_claim_amount,
        AVG(loss_ratio) OVER (
            ORDER BY year_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ) AS rolling_3m_loss_ratio,
        LAG(total_claim_amount, 12) OVER (ORDER BY year_month) AS prev_year_claim_amount
    FROM monthly_metrics
)
SELECT
    year,
    month,
    year_month,
    policy_count,
    total_exposure,
    total_claims,
    total_claim_amount,
    total_estimated_premium,
    claim_frequency,
    claim_severity,
    loss_ratio,
    ytd_claim_amount,
    rolling_3m_loss_ratio,
    prev_year_claim_amount,
    (CAST(total_claim_amount AS DOUBLE PRECISION) - prev_year_claim_amount)
        / NULLIF(prev_year_claim_amount, 0.0) AS yoy_claim_amount_pct
FROM with_lag;

DROP VIEW IF EXISTS vw_risk_segment_kpi;
CREATE VIEW vw_risk_segment_kpi AS
WITH seg_agg AS (
    SELECT
        p.driv_age_band,
        p.bonus_malus_band,
        p.area_code,
        COUNT(*) AS policy_count,
        SUM(f.exposure) AS total_exposure,
        SUM(f.claim_count) AS total_claims,
        SUM(f.claim_amount) AS total_claim_amount,
        SUM(f.estimated_premium) AS total_estimated_premium
    FROM fact_claims f
    INNER JOIN dim_policy p ON f.policy_id = p.policy_id
    GROUP BY p.driv_age_band, p.bonus_malus_band, p.area_code
),
seg_metrics AS (
    SELECT
        driv_age_band,
        bonus_malus_band,
        area_code,
        policy_count,
        total_exposure,
        total_claims,
        total_claim_amount,
        total_estimated_premium,
        CAST(total_claims AS DOUBLE PRECISION) / NULLIF(total_exposure, 0.0) AS claim_frequency,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_claims, 0.0) AS claim_severity,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_exposure, 0.0) AS pure_premium,
        CAST(total_claim_amount AS DOUBLE PRECISION) / NULLIF(total_estimated_premium, 0.0) AS loss_ratio
    FROM seg_agg
)
SELECT
    driv_age_band,
    bonus_malus_band,
    area_code,
    policy_count,
    total_exposure,
    total_claims,
    total_claim_amount,
    total_estimated_premium,
    claim_frequency,
    claim_severity,
    pure_premium,
    loss_ratio,
    RANK() OVER (ORDER BY claim_frequency DESC) AS frequency_risk_rank,
    DENSE_RANK() OVER (ORDER BY loss_ratio DESC) AS loss_ratio_risk_rank
FROM seg_metrics;
