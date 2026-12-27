-- ============================================================================
-- sigortafiyatlandirma — Yildiz Sema (Star Schema)
-- Uyumluluk: PostgreSQL 16 & SQLite 3 (ANSI SQL)
-- ============================================================================

CREATE TABLE IF NOT EXISTS dim_region (
    region_key INTEGER PRIMARY KEY,
    region_code TEXT NOT NULL UNIQUE,
    region_name TEXT NOT NULL,
    avg_density DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    year_month TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_policy (
    policy_id INTEGER PRIMARY KEY,
    area_code TEXT NOT NULL,
    veh_power INTEGER NOT NULL,
    veh_age INTEGER NOT NULL,
    driv_age INTEGER NOT NULL,
    driv_age_band TEXT NOT NULL,
    bonus_malus INTEGER NOT NULL,
    bonus_malus_band TEXT NOT NULL,
    veh_brand TEXT NOT NULL,
    veh_gas TEXT NOT NULL,
    density DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_claims (
    claim_fact_id INTEGER PRIMARY KEY,
    policy_id INTEGER NOT NULL UNIQUE REFERENCES dim_policy(policy_id),
    region_key INTEGER NOT NULL REFERENCES dim_region(region_key),
    date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
    exposure DOUBLE PRECISION NOT NULL,
    claim_count INTEGER NOT NULL,
    has_claim INTEGER NOT NULL,
    claim_amount DOUBLE PRECISION NOT NULL,
    estimated_premium DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_fact_claims_region ON fact_claims(region_key);
CREATE INDEX IF NOT EXISTS idx_fact_claims_date ON fact_claims(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_claims_has_claim ON fact_claims(has_claim);
CREATE INDEX IF NOT EXISTS idx_dim_policy_driv_age_band ON dim_policy(driv_age_band);
CREATE INDEX IF NOT EXISTS idx_dim_policy_bonus_malus_band ON dim_policy(bonus_malus_band);
