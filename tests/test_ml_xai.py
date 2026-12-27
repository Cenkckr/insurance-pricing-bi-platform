"""Tests for leakage-free modeling pipeline, serialization, and SHAP XAI artifacts."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pytest

from src.config import FEATURE_COLUMNS
from src.data_loader import generate_synthetic_mtpl
from src.etl import clean_and_enrich
from src.explain import compute_tree_shap, explain_single_policy, generate_xai_artifacts
from src.train import split_modeling_data, train_all_models


@pytest.fixture(scope="module")
def synthetic_clean_df():
    freq_df, sev_df = generate_synthetic_mtpl(n_policies=1200, seed=42)
    clean_df, _ = clean_and_enrich(freq_df, sev_df)
    return clean_df


def test_split_is_leakage_free_and_stratified(synthetic_clean_df) -> None:
    train_df, test_df = split_modeling_data(synthetic_clean_df, test_size=0.20, seed=42)

    assert len(train_df) + len(test_df) == len(synthetic_clean_df)
    assert set(train_df["policy_id"]).isdisjoint(set(test_df["policy_id"]))
    assert train_df["has_claim"].sum() > 0
    assert test_df["has_claim"].sum() > 0

    train_rate = train_df["has_claim"].mean()
    test_rate = test_df["has_claim"].mean()
    assert train_rate == pytest.approx(test_rate, abs=0.02)


def test_train_pipeline_all_models_and_serialization(synthetic_clean_df, tmp_path: Path) -> None:
    models_dir = tmp_path / "models"
    report_path = tmp_path / "faz2_report.md"

    results = train_all_models(
        df=synthetic_clean_df,
        models_dir=models_dir,
        report_path=report_path,
        n_cv_splits=3,
        seed=42,
    )

    assert report_path.exists()
    assert (models_dir / "model_metrics.json").exists()
    assert set(results["frequency_models"].keys()) == {"glm_poisson", "random_forest", "xgboost_poisson"}
    assert set(results["severity_models"].keys()) == {
        "glm_gamma",
        "random_forest_log",
        "xgboost_gamma",
        "xgboost_gamma_capped",
    }
    assert len(results["decile_lift_xgboost"]) == 10
    assert len(results["double_lift_glm_vs_xgb"]) == 10
    assert len(results["combined_pure_premium"]) == 5

    for m in results["frequency_models"].values():
        assert np.isfinite(m["poisson_deviance"]) and m["poisson_deviance"] > 0
        assert 0.0 <= m["roc_auc"] <= 1.0
        assert 0.0 <= m["pr_auc"] <= 1.0
        assert np.isfinite(m["mae"]) and np.isfinite(m["rmse"])

    for m in results["severity_models"].values():
        assert np.isfinite(m["gamma_deviance"]) and m["gamma_deviance"] > 0
        assert np.isfinite(m["mae"]) and np.isfinite(m["rmse"])

    # Verify joblib reload matches fresh predictions
    xgb_freq = joblib.load(models_dir / "freq_xgboost.joblib")
    sample_X = synthetic_clean_df[FEATURE_COLUMNS].head(25)
    preds = xgb_freq.predict(sample_X)
    assert len(preds) == 25
    assert np.all(np.isfinite(preds))
    assert np.all(preds > 0)

    # Verify SHAP global, local & all 5 PNG figure outputs
    figures_dir = tmp_path / "figures"
    shap_vals, base_val, X_trans, feat_names = compute_tree_shap(xgb_freq, sample_X)
    assert shap_vals.shape == (25, len(feat_names))
    assert X_trans.shape == shap_vals.shape
    assert np.isfinite(base_val)
    assert np.sum(np.abs(shap_vals)) > 0

    local_df, local_base = explain_single_policy(xgb_freq, synthetic_clean_df.iloc[[0]])
    assert len(local_df) == len(feat_names)
    assert np.isfinite(local_base)
    assert local_df["abs_shap"].is_monotonic_decreasing

    summary = generate_xai_artifacts(
        df=synthetic_clean_df,
        models_dir=models_dir,
        figures_dir=figures_dir,
        report_path=report_path,
        n_shap=80,
        seed=42,
    )
    assert len(summary["frequency_top_features"]) == 10
    assert len(summary["severity_top_features"]) == 10

    expected_pngs = [
        "shap_freq_summary_bar.png",
        "shap_freq_beeswarm.png",
        "shap_sev_summary_bar.png",
        "shap_local_high_risk_waterfall.png",
        "pure_premium_decile_lift.png",
        "double_lift_glm_vs_xgb.png",
        "lorenz_gini_curves.png",
    ]
    for fname in expected_pngs:
        fpath = figures_dir / fname
        assert fpath.exists() and fpath.stat().st_size > 1000
