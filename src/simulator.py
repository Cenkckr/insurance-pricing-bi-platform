"""Interactive What-If tariff rate simulator with price elasticity & retention modeling."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import DEFAULT_PRICE_ELASTICITY


def simulate_tariff_scenario(
    df: pd.DataFrame,
    d10_rate_change: float = 0.20,
    d9_rate_change: float = 0.10,
    young_driver_surcharge: float = 0.15,
    malus_surcharge: float = 0.10,
    price_elasticity: float = DEFAULT_PRICE_ELASTICITY,
    pred_pure_premium: np.ndarray | None = None,
) -> dict:
    """Simulate portfolio Loss Ratio & retention under targeted tariff adjustments."""
    work = df[["exposure", "estimated_premium", "claim_amount", "driv_age", "bonus_malus"]].copy()
    if pred_pure_premium is not None:
        score = np.asarray(pred_pure_premium, dtype=float)
    else:
        score = (work["estimated_premium"] / np.maximum(work["exposure"], 1e-6)).to_numpy(dtype=float)

    work["risk_score"] = score
    work["decile"] = pd.qcut(work["risk_score"].rank(method="first"), q=10, labels=False) + 1

    rate_mult = np.ones(len(work), dtype=float)
    rate_mult = np.where(work["decile"] == 10, rate_mult * (1.0 + d10_rate_change), rate_mult)
    rate_mult = np.where(work["decile"] == 9, rate_mult * (1.0 + d9_rate_change), rate_mult)
    rate_mult = np.where(work["driv_age"] < 25, rate_mult * (1.0 + young_driver_surcharge), rate_mult)
    rate_mult = np.where(work["bonus_malus"] >= 100, rate_mult * (1.0 + malus_surcharge), rate_mult)

    pct_change = rate_mult - 1.0
    retention = np.clip(1.0 + price_elasticity * pct_change, 0.20, 1.05)

    work["new_premium"] = work["estimated_premium"] * rate_mult * retention
    work["new_claims"] = work["claim_amount"] * retention
    work["new_exposure"] = work["exposure"] * retention

    base_prem = float(work["estimated_premium"].sum())
    base_claims = float(work["claim_amount"].sum())
    base_exp = float(work["exposure"].sum())
    base_lr = base_claims / max(base_prem, 1e-6)

    new_prem = float(work["new_premium"].sum())
    new_claims = float(work["new_claims"].sum())
    new_exp = float(work["new_exposure"].sum())
    new_lr = new_claims / max(new_prem, 1e-6)

    decile_df = (
        work.groupby("decile", as_index=False)
        .agg(
            base_premium=("estimated_premium", "sum"),
            base_claims=("claim_amount", "sum"),
            new_premium=("new_premium", "sum"),
            new_claims=("new_claims", "sum"),
            avg_retention=("exposure", "count"),
        )
        .sort_values("decile")
    )
    decile_df["base_loss_ratio_pct"] = (decile_df["base_claims"] / decile_df["base_premium"].replace(0, np.nan)) * 100.0
    decile_df["new_loss_ratio_pct"] = (decile_df["new_claims"] / decile_df["new_premium"].replace(0, np.nan)) * 100.0

    return {
        "baseline": {
            "exposure": round(base_exp, 2),
            "total_premium": round(base_prem, 2),
            "total_claims": round(base_claims, 2),
            "loss_ratio": round(base_lr, 4),
            "underwriting_margin": round(base_prem - base_claims, 2),
        },
        "scenario": {
            "exposure": round(new_exp, 2),
            "total_premium": round(new_prem, 2),
            "total_claims": round(new_claims, 2),
            "loss_ratio": round(new_lr, 4),
            "underwriting_margin": round(new_prem - new_claims, 2),
            "retention_rate": round(new_exp / max(base_exp, 1e-6), 4),
            "loss_ratio_delta_pp": round((new_lr - base_lr) * 100.0, 2),
        },
        "decile_comparison": decile_df[["decile", "base_loss_ratio_pct", "new_loss_ratio_pct"]],
    }
