"""Live policy risk scoring and local SHAP explanation helpers for Streamlit & API use."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.config import FEATURE_COLUMNS, MODELS_DIR
from src.explain import explain_single_policy


def load_pricing_models(models_dir: Path = MODELS_DIR) -> dict:
    """Load persisted XGBoost, Tweedie, and GLM frequency/severity pricing pipelines."""
    models_dir = Path(models_dir)
    models = {
        "freq_xgboost": joblib.load(models_dir / "freq_xgboost.joblib"),
        "sev_xgboost": joblib.load(models_dir / "sev_xgboost.joblib"),
        "freq_glm": joblib.load(models_dir / "freq_glm.joblib"),
        "sev_glm": joblib.load(models_dir / "sev_glm.joblib"),
    }
    tweedie_path = models_dir / "pp_tweedie_xgboost.joblib"
    if tweedie_path.exists():
        models["pp_tweedie_xgboost"] = joblib.load(tweedie_path)
    return models


def _classify_risk_tier(pure_premium: float, portfolio_avg: float) -> str:
    ratio = pure_premium / max(portfolio_avg, 1e-6)
    if ratio < 0.75:
        return "Low Risk"
    if ratio < 1.25:
        return "Moderate Risk"
    if ratio < 2.00:
        return "Elevated Risk"
    return "High Risk"


def score_policy(
    policy_input: dict,
    models: dict,
    exposure: float = 1.0,
    expense_loading: float = 0.25,
    portfolio_avg_pure_premium: float = 167.18,
) -> dict:
    """Score a single policy underwriting profile using XGBoost & GLM with local SHAP."""
    if not (0.0 < exposure <= 1.0):
        raise ValueError("exposure must be in (0, 1.0]")
    if not (0.0 <= expense_loading < 0.8):
        raise ValueError("expense_loading must be in [0, 0.8)")

    policy_df = pd.DataFrame([{col: policy_input[col] for col in FEATURE_COLUMNS}])

    xgb_freq = float(np.clip(models["freq_xgboost"].predict(policy_df)[0], 1e-6, None))
    xgb_sev = float(np.clip(models["sev_xgboost"].predict(policy_df)[0], 1.0, None))
    xgb_prob = float(1.0 - np.exp(-xgb_freq * exposure))
    xgb_pp = xgb_freq * xgb_sev
    xgb_expected_loss = xgb_pp * exposure
    xgb_quote = xgb_expected_loss / (1.0 - expense_loading)

    glm_freq = float(np.clip(models["freq_glm"].predict(policy_df)[0], 1e-6, None))
    glm_sev = float(np.clip(models["sev_glm"].predict(policy_df)[0], 1.0, None))
    glm_prob = float(1.0 - np.exp(-glm_freq * exposure))
    glm_pp = glm_freq * glm_sev
    glm_expected_loss = glm_pp * exposure
    glm_quote = glm_expected_loss / (1.0 - expense_loading)

    local_shap_df, local_base_value = explain_single_policy(models["freq_xgboost"], policy_df)

    result = {
        "xgboost": {
            "frequency": xgb_freq,
            "claim_probability": xgb_prob,
            "severity": xgb_sev,
            "pure_premium": xgb_pp,
            "expected_loss": xgb_expected_loss,
            "technical_quote": xgb_quote,
        },
        "glm": {
            "frequency": glm_freq,
            "claim_probability": glm_prob,
            "severity": glm_sev,
            "pure_premium": glm_pp,
            "expected_loss": glm_expected_loss,
            "technical_quote": glm_quote,
        },
        "risk_tier": _classify_risk_tier(xgb_pp, portfolio_avg_pure_premium),
        "risk_index_vs_portfolio": float(xgb_pp / max(portfolio_avg_pure_premium, 1e-6)),
        "local_shap_df": local_shap_df,
        "local_base_value": local_base_value,
    }
    if "pp_tweedie_xgboost" in models:
        tw_pp = float(np.clip(models["pp_tweedie_xgboost"].predict(policy_df)[0], 1e-4, None))
        tw_exp_loss = tw_pp * exposure
        result["xgboost_tweedie"] = {
            "pure_premium": tw_pp,
            "expected_loss": tw_exp_loss,
            "technical_quote": tw_exp_loss / (1.0 - expense_loading),
        }
    return result
