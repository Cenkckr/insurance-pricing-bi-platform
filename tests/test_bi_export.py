"""Tests for Power BI DAX documentation, CSV star-schema export, and BI dashboard PNGs."""

from __future__ import annotations

from pathlib import Path

from src.bi_export import generate_bi_assets
from src.config import BI_DIR, SQL_DIR
from src.data_loader import generate_synthetic_mtpl
from src.etl import build_star_schema_tables, clean_and_enrich, load_warehouse


def test_dax_measures_doc_contains_required_measures_and_valid_tables() -> None:
    dax_path = BI_DIR / "dax_measures.md"
    assert dax_path.exists()
    content = dax_path.read_text(encoding="utf-8")

    required_measures = [
        "Loss Ratio",
        "Claim Frequency",
        "Claim Severity",
        "Pure Premium",
        "YoY Claim Amount %",
        "YTD Claim Amount",
        "Rolling 3M Loss Ratio",
        "Region Loss Ratio Rank",
    ]
    for measure in required_measures:
        assert measure in content, f"Missing DAX measure: {measure}"

    for table in ["fact_claims", "dim_policy", "dim_region", "dim_date"]:
        assert table in content, f"Missing star schema table reference: {table}"


def test_bi_export_generates_csvs_and_executive_screenshots(tmp_path: Path) -> None:
    freq_df, sev_df = generate_synthetic_mtpl(n_policies=1000, seed=42)
    clean_df, _ = clean_and_enrich(freq_df, sev_df)
    tables = build_star_schema_tables(clean_df)

    db_path = tmp_path / "bi_test.sqlite"
    db_url = f"sqlite:///{db_path.as_posix()}"
    load_warehouse(tables, db_url, SQL_DIR)

    csv_dir = tmp_path / "bi_export"
    shots_dir = tmp_path / "screenshots"
    report_path = tmp_path / "faz3_bi_report.md"

    counts = generate_bi_assets(
        db_url=db_url,
        screenshots_dir=shots_dir,
        csv_dir=csv_dir,
        report_path=report_path,
    )

    assert report_path.exists()
    expected_csvs = [
        "dim_region.csv",
        "dim_date.csv",
        "dim_policy.csv",
        "fact_claims.csv",
        "kpi_region_summary.csv",
        "kpi_monthly_trend.csv",
        "kpi_risk_segments.csv",
    ]
    for fname in expected_csvs:
        fpath = csv_dir / fname
        assert fpath.exists() and fpath.stat().st_size > 0
        assert counts[fname] > 0

    assert counts["fact_claims.csv"] == len(clean_df)
    assert counts["dim_policy.csv"] == len(clean_df)

    expected_pngs = [
        "01_executive_kpi_overview.png",
        "02_regional_loss_ratio_map.png",
        "03_risk_segment_heatmap.png",
    ]
    for fname in expected_pngs:
        fpath = shots_dir / fname
        assert fpath.exists() and fpath.stat().st_size > 5000
