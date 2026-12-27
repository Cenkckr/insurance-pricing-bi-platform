"""Tests for v1.1 upgrades: PSI/CSI drift, fraud triage, What-If simulator & Tweedie."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src.data_loader import generate_synthetic_mtpl
from src.etl import clean_and_enrich
from src.monitoring import compute_psi, run_governance_audit
from src.simulator import simulate_tariff_scenario
from src.train import train_all_models


def test_compute_psi_detects_shift() -> None:
    rng = np.random.default_rng(42)
    base = rng.normal(0.0, 1.0, size=2000)
    stable = rng.normal(0.0, 1.0, size=2000)
    shifted = rng.normal(1.2, 1.0, size=2000)

    assert compute_psi(base, stable) < 0.10
    assert compute_psi(base, shifted) >= 0.25


def test_governance_audit_and_fraud_triage(tmp_path: Path) -> None:
    freq_df, sev_df = generate_synthetic_mtpl(n_policies=1200, seed=42)
    clean_df, _ = clean_and_enrich(freq_df, sev_df)

    models_dir = tmp_path / "models"
    figures_dir = tmp_path / "figures"
    report_path = tmp_path / "gov_report.md"
    gov_json = tmp_path / "gov_metrics.json"

    train_res = train_all_models(clean_df, models_dir=models_dir, n_cv_splits=2, seed=42)
    assert "GLM Tweedie (p=1.5)" in train_res["combined_pure_premium"]
    assert "XGBoost Tweedie (p=1.5)" in train_res["combined_pure_premium"]
    assert "XGBoost Calibrated (Large-Loss + Balance)" in train_res["combined_pure_premium"]
    assert len(train_res["double_lift_glm_vs_xgb"]) == 10
    assert len(train_res["lorenz_curves"]["XGBoost Tweedie"]) == 21
    assert train_res["cv_stability"]["xgboost_poisson"]["n_splits"] == 2

    gov_res = run_governance_audit(
        df=clean_df,
        models_dir=models_dir,
        figures_dir=figures_dir,
        report_path=report_path,
        governance_json_path=gov_json,
        seed=42,
    )
    assert report_path.exists()
    assert gov_json.exists()
    assert (figures_dir / "governance_psi_and_calibration.png").stat().st_size > 5000
    assert gov_res["stress_shift_verification"]["feature_csi"]["bonus_malus"]["psi"] >= 0.10
    assert gov_res["fraud_triage"]["total_claim_policies"] > 0
    assert len(gov_res["segment_calibration"]["driv_age_band"]) > 0


def test_tariff_what_if_simulator_impact_and_elasticity() -> None:
    freq_df, sev_df = generate_synthetic_mtpl(n_policies=1000, seed=42)
    clean_df, _ = clean_and_enrich(freq_df, sev_df)

    res = simulate_tariff_scenario(
        clean_df,
        d10_rate_change=0.25,
        d9_rate_change=0.15,
        young_driver_surcharge=0.15,
        malus_surcharge=0.10,
        price_elasticity=-0.35,
    )
    assert res["scenario"]["loss_ratio"] < res["baseline"]["loss_ratio"]
    assert res["scenario"]["retention_rate"] < 1.0
    assert len(res["decile_comparison"]) == 10
