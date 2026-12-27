"""ETL pipeline: clean/enrich freMTPL2, build star schema, load SQL DW & query KPI views."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

from src.config import (
    CLAIM_NB_CAP,
    DATA_RAW_DIR,
    EXPOSURE_CAP,
    MODELING_DATASET_PATH,
    RANDOM_SEED,
    REGION_NAME_MAP,
    SQL_DIR,
    SYNTHETIC_DEFAULT_N,
    get_database_url,
)
from src.data_loader import generate_synthetic_mtpl, load_fremtpl2_raw

MONTH_NAMES = [
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]


def _assign_driv_age_band(driv_age: pd.Series) -> pd.Series:
    bins = [0, 24, 34, 49, 64, 200]
    labels = ["18-24", "25-34", "35-49", "50-64", "65+"]
    return pd.cut(driv_age, bins=bins, labels=labels, right=True).astype(str)


def _assign_bonus_malus_band(bonus_malus: pd.Series) -> pd.Series:
    bins = [0, 50, 75, 99, 125, 500]
    labels = ["50 (Max Bonus)", "51-75", "76-99", "100-125", "126+"]
    return pd.cut(bonus_malus, bins=bins, labels=labels, right=True).astype(str)


def _compute_estimated_premium(df: pd.DataFrame) -> pd.Series:
    """Deterministic actuarial technical premium proxy (freMTPL2 lacks actual tariff premiums)."""
    area_factor = df["Area"].map(
        {"A": 0.85, "B": 0.92, "C": 1.00, "D": 1.12, "E": 1.25, "F": 1.40}
    ).fillna(1.0)
    driv_age_factor = np.where(
        df["DrivAge"] < 25,
        1.40,
        np.where(df["DrivAge"] <= 34, 1.10, np.where(df["DrivAge"] >= 65, 1.12, 0.96)),
    )
    bm_factor = df["BonusMalus"].astype(float) / 60.0
    power_factor = 0.85 + 0.03 * (df["VehPower"].astype(float) - 4.0)
    base_annual_rate = 185.0
    premium = base_annual_rate * df["Exposure"].astype(float) * area_factor * driv_age_factor * bm_factor * power_factor
    return np.round(np.maximum(premium, 1.0), 2)


def _assign_deterministic_policy_date(policy_ids: pd.Series) -> pd.Series:
    """Assign deterministic underwriting dates across 2023-01-01..2024-12-31 for trend/YoY views."""
    start = pd.Timestamp("2023-01-01")
    total_days = 731  # 2023 (365) + 2024 leap year (366)
    offsets = (policy_ids.astype("int64").abs() * 2654435761) % total_days
    return start + pd.to_timedelta(offsets, unit="D")


def clean_and_enrich(
    freq_df: pd.DataFrame,
    sev_df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    """Clean raw frequency/severity frames, reconcile anomalies, and enrich for DW & ML."""
    freq = freq_df.copy()
    sev = sev_df.copy()

    raw_freq_rows = len(freq)
    raw_sev_rows = len(sev)

    # Strip quotes/whitespace on categorical columns
    for col in ["Area", "VehBrand", "VehGas", "Region"]:
        if col in freq.columns:
            freq[col] = freq[col].astype(str).str.strip().str.strip("'\"")

    # Normalize IDpol
    freq["IDpol"] = pd.to_numeric(freq["IDpol"], errors="coerce")
    freq = freq.dropna(subset=["IDpol"]).copy()
    freq["IDpol"] = freq["IDpol"].astype("int64")

    # Deduplicate policy IDs if any unexpected duplicate appears
    duplicate_policy_rows = int(freq.duplicated(subset=["IDpol"]).sum())
    if duplicate_policy_rows > 0:
        freq = freq.drop_duplicates(subset=["IDpol"], keep="first").copy()

    # Numeric cleanup
    for col in ["ClaimNb", "VehPower", "VehAge", "DrivAge", "BonusMalus"]:
        freq[col] = pd.to_numeric(freq[col], errors="coerce").fillna(0).astype("int64")
    for col in ["Exposure", "Density"]:
        freq[col] = pd.to_numeric(freq[col], errors="coerce").fillna(0.0).astype("float64")

    # Exposure & claim count capping
    non_positive_exposure_dropped = int((freq["Exposure"] <= 0).sum())
    freq = freq[freq["Exposure"] > 0].copy()
    exposure_capped_count = int((freq["Exposure"] > EXPOSURE_CAP).sum())
    freq["Exposure"] = freq["Exposure"].clip(upper=EXPOSURE_CAP)

    claimnb_capped_count = int((freq["ClaimNb"] > CLAIM_NB_CAP).sum())
    freq["ClaimNb_raw"] = freq["ClaimNb"]
    freq["ClaimNb"] = freq["ClaimNb"].clip(lower=0, upper=CLAIM_NB_CAP)

    # Aggregate severity BEFORE join to prevent policy row duplication
    if len(sev) > 0:
        sev["IDpol"] = pd.to_numeric(sev["IDpol"], errors="coerce")
        sev["ClaimAmount"] = pd.to_numeric(sev["ClaimAmount"], errors="coerce")
        sev = sev.dropna(subset=["IDpol", "ClaimAmount"]).copy()
        sev["IDpol"] = sev["IDpol"].astype("int64")
        sev = sev[sev["ClaimAmount"] > 0].copy()

        freq_id_set = set(freq["IDpol"].tolist())
        sev_agg = (
            sev.groupby("IDpol", as_index=False)
            .agg(
                claim_amount=("ClaimAmount", "sum"),
                sev_claim_rows=("ClaimAmount", "count"),
            )
        )
        sev_orphan_policies = int((~sev_agg["IDpol"].isin(freq_id_set)).sum())
    else:
        sev_agg = pd.DataFrame(
            {
                "IDpol": pd.Series(dtype="int64"),
                "claim_amount": pd.Series(dtype="float64"),
                "sev_claim_rows": pd.Series(dtype="int64"),
            }
        )
        sev_orphan_policies = 0

    merged = freq.merge(sev_agg, on="IDpol", how="left")
    merged["claim_amount"] = merged["claim_amount"].fillna(0.0).round(2)
    merged["sev_claim_rows"] = merged["sev_claim_rows"].fillna(0).astype("int64")

    # Audit & reconcile frequency-severity mismatches (well-known quirk in freMTPL2)
    freq_claims_without_sev = int(((merged["ClaimNb"] > 0) & (merged["claim_amount"] == 0)).sum())
    zero_claimnb_with_sev = int(((merged["ClaimNb"] == 0) & (merged["claim_amount"] > 0)).sum())

    # Keep claim_count strictly consistent with realized monetary claims for severity/loss-ratio KPIs
    reconciled_count = np.where(
        merged["claim_amount"] <= 0,
        0,
        np.maximum(merged["ClaimNb"], 1),
    )
    merged["claim_count"] = np.clip(reconciled_count, 0, CLAIM_NB_CAP).astype("int64")
    merged["has_claim"] = (merged["claim_amount"] > 0).astype("int64")

    # Derived bands & documented enrichments
    merged["driv_age_band"] = _assign_driv_age_band(merged["DrivAge"])
    merged["bonus_malus_band"] = _assign_bonus_malus_band(merged["BonusMalus"])
    merged["estimated_premium"] = _compute_estimated_premium(merged)
    merged["policy_date"] = _assign_deterministic_policy_date(merged["IDpol"])

    # Standardize column names
    merged = merged.rename(
        columns={
            "IDpol": "policy_id",
            "Area": "area_code",
            "VehPower": "veh_power",
            "VehAge": "veh_age",
            "DrivAge": "driv_age",
            "BonusMalus": "bonus_malus",
            "VehBrand": "veh_brand",
            "VehGas": "veh_gas",
            "Density": "density",
            "Region": "region_code",
            "Exposure": "exposure",
        }
    )

    audit = {
        "raw_freq_rows": raw_freq_rows,
        "raw_sev_rows": raw_sev_rows,
        "duplicate_policy_rows_dropped": duplicate_policy_rows,
        "non_positive_exposure_dropped": non_positive_exposure_dropped,
        "exposure_capped_count": exposure_capped_count,
        "claimnb_capped_count": claimnb_capped_count,
        "sev_orphan_policies": sev_orphan_policies,
        "freq_claims_without_sev": freq_claims_without_sev,
        "zero_claimnb_with_sev": zero_claimnb_with_sev,
        "clean_policy_rows": len(merged),
        "total_exposure": round(float(merged["exposure"].sum()), 2),
        "total_claims_reconciled": int(merged["claim_count"].sum()),
        "claim_policy_count": int(merged["has_claim"].sum()),
        "total_claim_amount": round(float(merged["claim_amount"].sum()), 2),
        "total_estimated_premium": round(float(merged["estimated_premium"].sum()), 2),
    }
    return merged, audit


def build_star_schema_tables(clean_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build normalized star schema DataFrames matching sql/schema.sql."""
    # dim_region
    dim_region = (
        clean_df.groupby("region_code", as_index=False)["density"]
        .mean()
        .sort_values("region_code")
        .reset_index(drop=True)
    )
    dim_region["region_key"] = np.arange(1, len(dim_region) + 1, dtype="int64")
    dim_region["region_name"] = dim_region["region_code"].map(lambda c: REGION_NAME_MAP.get(c, c))
    dim_region["avg_density"] = dim_region["density"].round(2)
    dim_region = dim_region[["region_key", "region_code", "region_name", "avg_density"]]

    # dim_date
    unique_dates = pd.DataFrame({"dt": sorted(pd.to_datetime(clean_df["policy_date"]).unique())})
    dim_date = pd.DataFrame(
        {
            "date_key": unique_dates["dt"].dt.strftime("%Y%m%d").astype("int64"),
            "full_date": unique_dates["dt"].dt.strftime("%Y-%m-%d"),
            "year": unique_dates["dt"].dt.year.astype("int64"),
            "quarter": unique_dates["dt"].dt.quarter.astype("int64"),
            "month": unique_dates["dt"].dt.month.astype("int64"),
            "month_name": unique_dates["dt"].dt.month.map(lambda m: MONTH_NAMES[int(m)]),
            "year_month": unique_dates["dt"].dt.strftime("%Y-%m"),
        }
    ).reset_index(drop=True)

    # dim_policy
    dim_policy = clean_df[
        [
            "policy_id",
            "area_code",
            "veh_power",
            "veh_age",
            "driv_age",
            "driv_age_band",
            "bonus_malus",
            "bonus_malus_band",
            "veh_brand",
            "veh_gas",
            "density",
        ]
    ].copy()
    dim_policy["density"] = dim_policy["density"].round(2)

    # fact_claims
    region_lookup = dict(zip(dim_region["region_code"], dim_region["region_key"], strict=True))
    date_keys = pd.to_datetime(clean_df["policy_date"]).dt.strftime("%Y%m%d").astype("int64")

    fact_claims = pd.DataFrame(
        {
            "claim_fact_id": np.arange(1, len(clean_df) + 1, dtype="int64"),
            "policy_id": clean_df["policy_id"].astype("int64"),
            "region_key": clean_df["region_code"].map(region_lookup).astype("int64"),
            "date_key": date_keys,
            "exposure": clean_df["exposure"].round(6),
            "claim_count": clean_df["claim_count"].astype("int64"),
            "has_claim": clean_df["has_claim"].astype("int64"),
            "claim_amount": clean_df["claim_amount"].round(2),
            "estimated_premium": clean_df["estimated_premium"].round(2),
        }
    )

    return {
        "dim_region": dim_region,
        "dim_date": dim_date,
        "dim_policy": dim_policy,
        "fact_claims": fact_claims,
    }


def _execute_sql_script_sqlalchemy(conn, script_text: str) -> None:
    statements = [stmt.strip() for stmt in script_text.split(";") if stmt.strip()]
    for stmt in statements:
        conn.execute(text(stmt))


def load_warehouse(
    tables: dict[str, pd.DataFrame],
    db_url: str,
    sql_dir: Path = SQL_DIR,
) -> dict[str, pd.DataFrame]:
    """Load star schema tables into SQLite or PostgreSQL and return queried KPI views."""
    schema_sql = (sql_dir / "schema.sql").read_text(encoding="utf-8")
    views_sql = (sql_dir / "kpi_views.sql").read_text(encoding="utf-8")

    is_sqlite = db_url.startswith("sqlite:///")
    if is_sqlite:
        db_file = Path(db_url.removeprefix("sqlite:///"))
        db_file.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_file) as raw_conn:
            raw_conn.execute("PRAGMA foreign_keys = ON;")
            raw_conn.executescript(schema_sql)
            # Clear existing rows in FK-safe order
            for tbl in ["fact_claims", "dim_policy", "dim_date", "dim_region"]:
                raw_conn.execute(f"DELETE FROM {tbl};")
            for tbl in ["dim_region", "dim_date", "dim_policy", "fact_claims"]:
                tables[tbl].to_sql(tbl, raw_conn, if_exists="append", index=False, chunksize=20000)
            raw_conn.executescript(views_sql)
            fk_issues = raw_conn.execute("PRAGMA foreign_key_check;").fetchall()
            if fk_issues:
                raise RuntimeError(f"Foreign key violations detected: {fk_issues[:5]}")

            kpi_results = {
                "vw_portfolio_kpi_summary": pd.read_sql_query("SELECT * FROM vw_portfolio_kpi_summary", raw_conn),
                "vw_region_kpi": pd.read_sql_query(
                    "SELECT * FROM vw_region_kpi ORDER BY loss_ratio_rank ASC",
                    raw_conn,
                ),
                "vw_monthly_kpi_trend": pd.read_sql_query(
                    "SELECT * FROM vw_monthly_kpi_trend ORDER BY year_month ASC",
                    raw_conn,
                ),
                "vw_risk_segment_kpi": pd.read_sql_query(
                    "SELECT * FROM vw_risk_segment_kpi ORDER BY frequency_risk_rank ASC",
                    raw_conn,
                ),
            }
        return kpi_results

    # PostgreSQL / generic SQLAlchemy path
    engine = create_engine(db_url)
    with engine.begin() as conn:
        _execute_sql_script_sqlalchemy(conn, schema_sql)
        for tbl in ["fact_claims", "dim_policy", "dim_date", "dim_region"]:
            conn.execute(text(f"DELETE FROM {tbl}"))
        for tbl in ["dim_region", "dim_date", "dim_policy", "fact_claims"]:
            tables[tbl].to_sql(tbl, conn, if_exists="append", index=False, chunksize=10000)
        _execute_sql_script_sqlalchemy(conn, views_sql)

    with engine.connect() as conn:
        return {
            "vw_portfolio_kpi_summary": pd.read_sql_query(text("SELECT * FROM vw_portfolio_kpi_summary"), conn),
            "vw_region_kpi": pd.read_sql_query(
                text("SELECT * FROM vw_region_kpi ORDER BY loss_ratio_rank ASC"), conn
            ),
            "vw_monthly_kpi_trend": pd.read_sql_query(
                text("SELECT * FROM vw_monthly_kpi_trend ORDER BY year_month ASC"), conn
            ),
            "vw_risk_segment_kpi": pd.read_sql_query(
                text("SELECT * FROM vw_risk_segment_kpi ORDER BY frequency_risk_rank ASC"), conn
            ),
        }


def _write_etl_report(
    report_path: Path,
    mode: str,
    db_url: str,
    audit: dict,
    tables: dict[str, pd.DataFrame],
    kpis: dict[str, pd.DataFrame],
) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    port = kpis["vw_portfolio_kpi_summary"].iloc[0]
    top_regions = kpis["vw_region_kpi"].head(5)
    trend_sample = kpis["vw_monthly_kpi_trend"].tail(6)
    db_label = "SQLite fallback" if db_url.startswith("sqlite:///") else "PostgreSQL"

    def fmt_float(val, digits=4):
        return "ölçülmedi" if pd.isna(val) else f"{float(val):,.{digits}f}"

    lines = [
        "# Faz 1 ETL & Veri Ambarı Doğrulama Raporu",
        "",
        f"- **Veri Modu:** `{mode}`",
        f"- **Veritabanı:** `{db_label}`",
        "",
        "> [!NOTE] Türetilmiş Zenginleştirme Şeffaflığı",
        "> Ham `freMTPL2` veri seti sigortacı tarife primi ve poliçe takvim tarihi içermez.",
        "> `estimated_premium` (deterministik aktüeryal teknik prim yaklaşımı) ve `policy_date` (2023–2024 deterministik dönem ataması) KPI/trend görünümleri için türetilmiş alanlardır.",
        "",
        "## 1. Veri Kalitesi & Mutabakat (Gerçek Ölçümler)",
        "",
        "| Metrik | Değer |",
        "|---|---|",
    ]
    for key, val in audit.items():
        if isinstance(val, float):
            lines.append(f"| `{key}` | {val:,.2f} |")
        else:
            lines.append(f"| `{key}` | {val:,} |")

    lines.extend([
        "",
        "## 2. Yıldız Şema Tablo Satır Sayıları",
        "",
        "| Tablo | Satır Sayısı |",
        "|---|---|",
    ])
    for name, df in tables.items():
        lines.append(f"| `{name}` | {len(df):,} |")

    lines.extend([
        "",
        "## 3. Portföy KPI Özeti (`vw_portfolio_kpi_summary`)",
        "",
        "| KPI | Değer |",
        "|---|---|",
        f"| Poliçe Sayısı | {int(port['policy_count']):,} |",
        f"| Toplam Maruziyet (Exposure) | {fmt_float(port['total_exposure'], 2)} |",
        f"| Toplam Hasar Adedi (Mutabık) | {int(port['total_claims']):,} |",
        f"| Hasarlı Poliçe Sayısı | {int(port['claim_policy_count']):,} |",
        f"| Toplam Hasar Tutarı | {fmt_float(port['total_claim_amount'], 2)} |",
        f"| Toplam Tahmini Prim | {fmt_float(port['total_estimated_premium'], 2)} |",
        f"| Hasar Frekansı | {fmt_float(port['claim_frequency'], 4)} |",
        f"| Hasar Şiddeti (Ort. Hasar) | {fmt_float(port['claim_severity'], 2)} |",
        f"| Saf Prim (Pure Premium) | {fmt_float(port['pure_premium'], 2)} |",
        f"| Hasar / Prim Oranı (Loss Ratio) | {fmt_float(port['loss_ratio'], 4)} |",
        "",
        "## 4. En Yüksek Hasar/Prim Oranlı İlk 5 Bölge (`vw_region_kpi`)",
        "",
        "| Sıra | Bölge | Poliçe | Frekans | Şiddet | Loss Ratio | Hasar Payı |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ])
    for _, row in top_regions.iterrows():
        lines.append(
            f"| {int(row['loss_ratio_rank'])} | {row['region_code']} ({row['region_name']}) "
            f"| {int(row['policy_count']):,} | {fmt_float(row['claim_frequency'], 4)} "
            f"| {fmt_float(row['claim_severity'], 2)} | {fmt_float(row['loss_ratio'], 4)} "
            f"| {fmt_float(row['claim_amount_share'] * 100, 2)}% |"
        )

    lines.extend([
        "",
        "## 5. Aylık KPI Trend Örneği — Son 6 Ay (`vw_monthly_kpi_trend`)",
        "",
        "| Yıl-Ay | Poliçe | Hasar Tutarı | YTD Hasar | 3A Ort. Loss Ratio | YoY % |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for _, row in trend_sample.iterrows():
        yoy = "ölçülmedi" if pd.isna(row["yoy_claim_amount_pct"]) else f"{float(row['yoy_claim_amount_pct']) * 100:+.2f}%"
        lines.append(
            f"| {row['year_month']} | {int(row['policy_count']):,} "
            f"| {fmt_float(row['total_claim_amount'], 2)} | {fmt_float(row['ytd_claim_amount'], 2)} "
            f"| {fmt_float(row['rolling_3m_loss_ratio'], 4)} | {yoy} |"
        )

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_etl(
    mode: str = "real",
    db_url: str | None = None,
    n_synthetic: int = SYNTHETIC_DEFAULT_N,
    report_path: Path | None = None,
    export_bi_csv_dir: Path | None = None,
    modeling_output_path: Path | None = MODELING_DATASET_PATH,
    force_download: bool = False,
) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Run full ETL pipeline from raw load to SQL star schema and KPI verification."""
    if mode == "real":
        freq_df, sev_df = load_fremtpl2_raw(DATA_RAW_DIR, force_download=force_download)
    elif mode == "synthetic":
        freq_df, sev_df = generate_synthetic_mtpl(n_policies=n_synthetic, seed=RANDOM_SEED)
    else:
        raise ValueError(f"Unsupported mode: {mode}. Use 'real' or 'synthetic'.")

    clean_df, audit = clean_and_enrich(freq_df, sev_df)
    tables = build_star_schema_tables(clean_df)

    # Save modeling dataset for Faz 2
    if modeling_output_path is not None:
        modeling_output_path = Path(modeling_output_path)
        modeling_output_path.parent.mkdir(parents=True, exist_ok=True)
        clean_df.to_parquet(modeling_output_path, index=False)

    # Optional CSV export for Power BI Desktop import
    if export_bi_csv_dir is not None:
        export_dir = Path(export_bi_csv_dir)
        export_dir.mkdir(parents=True, exist_ok=True)
        for name, df in tables.items():
            df.to_csv(export_dir / f"{name}.csv", index=False)

    resolved_url = db_url or get_database_url()
    kpis = load_warehouse(tables, resolved_url, SQL_DIR)

    if report_path is not None:
        _write_etl_report(Path(report_path), mode, resolved_url, audit, tables, kpis)

    return audit, kpis


def main() -> None:
    parser = argparse.ArgumentParser(description="Insurance Pricing Star Schema ETL Pipeline")
    parser.add_argument("--mode", choices=["real", "synthetic"], default="real")
    parser.add_argument("--db-url", type=str, default=None, help="Override DATABASE_URL")
    parser.add_argument("--n-synthetic", type=int, default=SYNTHETIC_DEFAULT_N)
    parser.add_argument("--report", type=str, default=None, help="Optional markdown report path")
    parser.add_argument("--export-bi-csv", type=str, default=None, help="Export star schema CSVs for Power BI")
    parser.add_argument("--force-download", action="store_true")
    args = parser.parse_args()

    audit, kpis = run_etl(
        mode=args.mode,
        db_url=args.db_url,
        n_synthetic=args.n_synthetic,
        report_path=Path(args.report) if args.report else None,
        export_bi_csv_dir=Path(args.export_bi_csv) if args.export_bi_csv else None,
        force_download=args.force_download,
    )
    port = kpis["vw_portfolio_kpi_summary"].iloc[0]
    print(f"ETL completed ({args.mode}): {audit['clean_policy_rows']:,} policies loaded.")
    print(
        f"Portfolio KPI -> Frequency: {port['claim_frequency']:.4f}, "
        f"Severity: {port['claim_severity']:.2f}, "
        f"Loss Ratio: {port['loss_ratio']:.4f}"
    )


if __name__ == "__main__":
    main()
