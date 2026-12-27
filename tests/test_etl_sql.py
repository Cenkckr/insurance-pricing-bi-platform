"""Tests for synthetic data loader, ETL cleaning/reconciliation, star schema, and SQL KPI views."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.config import CLAIM_NB_CAP, EXPOSURE_CAP, SQL_DIR
from src.data_loader import (
    FREQ_REQUIRED_COLUMNS,
    SEV_REQUIRED_COLUMNS,
    generate_synthetic_mtpl,
)
from src.etl import build_star_schema_tables, clean_and_enrich, load_warehouse


def test_synthetic_data_determinism_and_schema() -> None:
    freq_a, sev_a = generate_synthetic_mtpl(n_policies=500, seed=42)
    freq_b, sev_b = generate_synthetic_mtpl(n_policies=500, seed=42)

    assert list(freq_a.columns) == FREQ_REQUIRED_COLUMNS
    assert list(sev_a.columns) == SEV_REQUIRED_COLUMNS
    assert len(freq_a) == 500
    pd.testing.assert_frame_equal(freq_a, freq_b)
    pd.testing.assert_frame_equal(sev_a, sev_b)


def test_clean_and_enrich_handles_quotes_capping_and_multiclaim_aggregation() -> None:
    freq_df = pd.DataFrame(
        {
            "IDpol": [1, 2, 3, 4, 5],
            "ClaimNb": [2, 6, 1, 0, 1],
            "Exposure": [1.5, 0.5, 0.0, 0.8, 1.0],
            "Area": ["'A'", " 'B' ", "C", "D", "E"],
            "VehPower": [5, 7, 6, 8, 9],
            "VehAge": [3, 4, 5, 2, 1],
            "DrivAge": [22, 40, 35, 70, 50],
            "BonusMalus": [95, 50, 70, 110, 130],
            "VehBrand": ["'B1'", "'B2'", "B3", "B4", "B5"],
            "VehGas": ["'Regular'", " 'Diesel' ", "Regular", "Diesel", "Regular"],
            "Density": [100.0, 200.0, 300.0, 400.0, 500.0],
            "Region": ["'R11'", "'R82'", "R93", "R11", "R82"],
        }
    )
    # Policy 1 has 2 severity rows (multi-claim -> must aggregate to 1500 without duplicating row)
    # Policy 4 has ClaimNb=0 with ClaimAmount=400 (mismatch reconciliation)
    # Policy 5 has ClaimNb=1 with no severity row (mismatch reconciliation)
    # Policy 999 is an orphan severity record not present in freq_df
    sev_df = pd.DataFrame(
        {
            "IDpol": [1, 1, 2, 4, 999],
            "ClaimAmount": [1000.0, 500.0, 2000.0, 400.0, 750.0],
        }
    )

    clean_df, audit = clean_and_enrich(freq_df, sev_df)

    # Policy 3 dropped due to non-positive exposure
    assert len(clean_df) == 4
    assert audit["non_positive_exposure_dropped"] == 1
    assert audit["exposure_capped_count"] == 1
    assert audit["claimnb_capped_count"] == 1
    assert audit["sev_orphan_policies"] == 1
    assert audit["zero_claimnb_with_sev"] == 1
    assert audit["freq_claims_without_sev"] == 1

    # No quote leftovers
    assert not clean_df["area_code"].str.contains("'").any()
    assert not clean_df["region_code"].str.contains("'").any()
    assert not clean_df["veh_gas"].str.contains("'").any()

    # Caps enforced
    assert clean_df["exposure"].max() <= EXPOSURE_CAP
    assert clean_df["claim_count"].max() <= CLAIM_NB_CAP

    # Multi-claim policy aggregated cleanly (no row duplication)
    pol1 = clean_df.loc[clean_df["policy_id"] == 1].iloc[0]
    assert pol1["claim_amount"] == pytest.approx(1500.0)
    assert pol1["claim_count"] == 2
    assert pol1["has_claim"] == 1

    # Policy 4 reconciled to claim_count=1; Policy 5 reconciled to claim_count=0
    assert clean_df.loc[clean_df["policy_id"] == 4, "claim_count"].iloc[0] == 1
    assert clean_df.loc[clean_df["policy_id"] == 5, "claim_count"].iloc[0] == 0


def test_star_schema_fk_integrity_and_sql_kpi_views(tmp_path: Path) -> None:
    freq_df, sev_df = generate_synthetic_mtpl(n_policies=1500, seed=42)
    clean_df, _ = clean_and_enrich(freq_df, sev_df)
    tables = build_star_schema_tables(clean_df)

    db_path = tmp_path / "test_dw.sqlite"
    db_url = f"sqlite:///{db_path.as_posix()}"
    kpis = load_warehouse(tables, db_url, SQL_DIR)

    # Verify table row counts & PK uniqueness directly in SQLite with FK check
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
        for tbl_name, df in tables.items():
            sql_count = conn.execute(f"SELECT COUNT(*) FROM {tbl_name}").fetchone()[0]
            assert sql_count == len(df)

    assert tables["dim_policy"]["policy_id"].is_unique
    assert tables["dim_region"]["region_key"].is_unique
    assert tables["dim_date"]["date_key"].is_unique
    assert tables["fact_claims"]["claim_fact_id"].is_unique

    # Ground-truth validation for vw_portfolio_kpi_summary
    port = kpis["vw_portfolio_kpi_summary"].iloc[0]
    expected_exp = clean_df["exposure"].sum()
    expected_claims = clean_df["claim_count"].sum()
    expected_amt = clean_df["claim_amount"].sum()
    expected_prem = clean_df["estimated_premium"].sum()

    assert int(port["policy_count"]) == len(clean_df)
    assert port["total_exposure"] == pytest.approx(expected_exp, rel=1e-6)
    assert int(port["total_claims"]) == int(expected_claims)
    assert port["total_claim_amount"] == pytest.approx(expected_amt, rel=1e-6)
    assert port["claim_frequency"] == pytest.approx(expected_claims / expected_exp, rel=1e-6)
    assert port["claim_severity"] == pytest.approx(expected_amt / expected_claims, rel=1e-6)
    assert port["pure_premium"] == pytest.approx(expected_amt / expected_exp, rel=1e-6)
    assert port["loss_ratio"] == pytest.approx(expected_amt / expected_prem, rel=1e-6)

    # Ground-truth validation for vw_region_kpi window functions
    reg = kpis["vw_region_kpi"]
    assert len(reg) == clean_df["region_code"].nunique()
    assert reg["claim_amount_share"].sum() == pytest.approx(1.0, rel=1e-6)
    assert reg["exposure_share"].sum() == pytest.approx(1.0, rel=1e-6)
    assert reg["loss_ratio"].is_monotonic_decreasing
    assert int(reg.iloc[0]["loss_ratio_rank"]) == 1

    # Ground-truth validation for vw_monthly_kpi_trend window functions
    trend = kpis["vw_monthly_kpi_trend"].sort_values("year_month").reset_index(drop=True)
    assert len(trend) == 24
    for _, grp in trend.groupby("year"):
        assert grp["ytd_claim_amount"].is_monotonic_increasing
    # Verify YoY lag matches 12 months prior
    row_m13 = trend.iloc[12]
    row_m1 = trend.iloc[0]
    assert row_m13["prev_year_claim_amount"] == pytest.approx(row_m1["total_claim_amount"], rel=1e-6)
    expected_yoy = (row_m13["total_claim_amount"] - row_m1["total_claim_amount"]) / row_m1["total_claim_amount"]
    assert row_m13["yoy_claim_amount_pct"] == pytest.approx(expected_yoy, rel=1e-6)

    # Verify rolling 3m average on month index 2
    expected_r3 = np.mean(trend.iloc[0:3]["loss_ratio"])
    assert trend.iloc[2]["rolling_3m_loss_ratio"] == pytest.approx(expected_r3, rel=1e-6)

    # Ground-truth validation for vw_risk_segment_kpi
    seg = kpis["vw_risk_segment_kpi"]
    assert len(seg) > 0
    assert seg["claim_frequency"].is_monotonic_decreasing
    assert int(seg.iloc[0]["frequency_risk_rank"]) == 1
