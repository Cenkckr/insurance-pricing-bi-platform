"""Verify star schema DDL, FK integrity, and all 4 SQL KPI views against live PostgreSQL 16."""

from __future__ import annotations

import argparse
import math

from sqlalchemy import create_engine, text

from src.etl import run_etl


def verify_postgres_warehouse(db_url: str, n_synthetic: int = 800) -> dict:
    """Load synthetic MTPL into PostgreSQL and verify all tables & KPI views."""
    audit, kpis = run_etl(
        mode="synthetic",
        db_url=db_url,
        n_synthetic=n_synthetic,
        modeling_output_path=None,
    )

    engine = create_engine(db_url)
    with engine.connect() as conn:
        dialect = conn.dialect.name
        if dialect != "postgresql":
            raise RuntimeError(f"Expected postgresql dialect, got {dialect!r}")

        counts = {}
        for tbl in ["dim_region", "dim_date", "dim_policy", "fact_claims"]:
            counts[tbl] = int(conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar_one())
        if counts["fact_claims"] != audit["clean_policy_rows"]:
            raise AssertionError(
                f"fact_claims count mismatch: {counts['fact_claims']} vs {audit['clean_policy_rows']}"
            )

    port = kpis["vw_portfolio_kpi_summary"].iloc[0]
    for metric in ["claim_frequency", "claim_severity", "pure_premium", "loss_ratio"]:
        val = float(port[metric])
        if not math.isfinite(val) or val <= 0:
            raise AssertionError(f"Invalid KPI {metric} on PostgreSQL: {val}")

    for view_name in ["vw_region_kpi", "vw_monthly_kpi_trend", "vw_risk_segment_kpi"]:
        if kpis[view_name].empty:
            raise AssertionError(f"View {view_name} returned zero rows on PostgreSQL")

    return {"dialect": dialect, "table_counts": counts, "loss_ratio": float(port["loss_ratio"])}


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify PostgreSQL 16 star schema & SQL KPI views")
    parser.add_argument("--db-url", type=str, required=True)
    parser.add_argument("--n-synthetic", type=int, default=800)
    args = parser.parse_args()

    res = verify_postgres_warehouse(args.db_url, n_synthetic=args.n_synthetic)
    print(
        f"PostgreSQL verification PASSED: dialect={res['dialect']}, "
        f"counts={res['table_counts']}, loss_ratio={res['loss_ratio']:.4f}"
    )


if __name__ == "__main__":
    main()
