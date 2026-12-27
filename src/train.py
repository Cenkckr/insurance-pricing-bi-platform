"""Leakage-free frequency, severity, and Tweedie pure-premium pricing pipelines."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import GammaRegressor, PoissonRegressor, TweedieRegressor
from sklearn.metrics import (
    average_precision_score,
    mean_absolute_error,
    mean_gamma_deviance,
    mean_poisson_deviance,
    mean_tweedie_deviance,
    median_absolute_error,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from src.config import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    LARGE_LOSS_CAP,
    MODELING_DATASET_PATH,
    MODELS_DIR,
    NUMERIC_FEATURES,
    RANDOM_SEED,
    REPORTS_DIR,
    SYNTHETIC_DEFAULT_N,
    TWEEDIE_POWER,
)
from src.data_loader import generate_synthetic_mtpl
from src.etl import clean_and_enrich


def split_modeling_data(
    df: pd.DataFrame,
    test_size: float = 0.20,
    seed: int = RANDOM_SEED,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Stratified 80/20 policy-level split guaranteeing zero policy_id leakage."""
    train_df, test_df = train_test_split(
        df,
        test_size=test_size,
        random_state=seed,
        stratify=df["has_claim"],
    )
    train_df = train_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)
    assert set(train_df["policy_id"]).isdisjoint(set(test_df["policy_id"])), (
        "Data leakage detected: overlapping policy_id between train and test splits!"
    )
    return train_df, test_df


def build_linear_preprocessor() -> ColumnTransformer:
    """Preprocessor for GLM baselines (scaled numerics + sparse OHE categoricals)."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=True), CATEGORICAL_FEATURES),
        ]
    )


def build_tree_preprocessor() -> ColumnTransformer:
    """Preprocessor for tree models (passthrough numerics + dense float32 OHE categoricals)."""
    return ColumnTransformer(
        transformers=[
            ("num", "passthrough", NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False, dtype=np.float32),
                CATEGORICAL_FEATURES,
            ),
        ]
    )


def compute_normalized_gini(
    actual_amount: np.ndarray,
    pred_pure_premium: np.ndarray,
    exposure: np.ndarray,
) -> float:
    """Compute exposure-weighted normalized actuarial Gini coefficient."""
    total_actual = float(np.sum(actual_amount))
    if total_actual <= 0.0:
        return 0.0

    def _lorenz_area(order_values: np.ndarray) -> float:
        idx = np.argsort(order_values, kind="mergesort")
        cum_exp = np.cumsum(exposure[idx]) / np.sum(exposure)
        cum_loss = np.cumsum(actual_amount[idx]) / total_actual
        cum_exp = np.concatenate([[0.0], cum_exp])
        cum_loss = np.concatenate([[0.0], cum_loss])
        # Trapezoidal integration under Lorenz curve (sorted ascending by risk)
        return float(0.5 - np.trapezoid(cum_loss, cum_exp))

    gini_model = _lorenz_area(pred_pure_premium)
    actual_pp = actual_amount / np.maximum(exposure, 1e-9)
    gini_oracle = _lorenz_area(actual_pp)
    if gini_oracle <= 1e-12:
        return 0.0
    return float(gini_model / gini_oracle)


def _compute_lorenz_points(
    actual_amount: np.ndarray,
    pred_pure_premium: np.ndarray,
    exposure: np.ndarray,
    n_points: int = 21,
) -> list[dict[str, float]]:
    total_actual = float(np.sum(actual_amount))
    total_exp = float(np.sum(exposure))
    if total_actual <= 0.0 or total_exp <= 0.0:
        return []

    idx = np.argsort(pred_pure_premium, kind="mergesort")
    cum_exp = np.concatenate([[0.0], np.cumsum(exposure[idx]) / total_exp])
    cum_loss = np.concatenate([[0.0], np.cumsum(actual_amount[idx]) / total_actual])

    grid = np.linspace(0.0, 1.0, n_points)
    interp_loss = np.interp(grid, cum_exp, cum_loss)
    return [
        {"exposure_share": round(float(g), 4), "loss_share": round(float(v), 4)}
        for g, v in zip(grid, interp_loss, strict=True)
    ]


def _compute_double_lift(
    exposure: np.ndarray,
    actual_amount: np.ndarray,
    glm_pp: np.ndarray,
    xgb_pp: np.ndarray,
    n_buckets: int = 10,
) -> list[dict[str, float | int]]:
    ratio = xgb_pp / np.maximum(glm_pp, 1e-6)
    temp = pd.DataFrame(
        {
            "exposure": exposure,
            "actual_amount": actual_amount,
            "glm_amount": glm_pp * exposure,
            "xgb_amount": xgb_pp * exposure,
            "ratio": ratio,
        }
    )
    temp["bucket"] = pd.qcut(temp["ratio"].rank(method="first"), q=n_buckets, labels=False) + 1
    grouped = (
        temp.groupby("bucket", as_index=False)
        .agg(
            policy_count=("exposure", "count"),
            total_exposure=("exposure", "sum"),
            actual_amount=("actual_amount", "sum"),
            glm_amount=("glm_amount", "sum"),
            xgb_amount=("xgb_amount", "sum"),
            avg_ratio=("ratio", "mean"),
        )
        .sort_values("bucket")
    )
    rows: list[dict[str, float | int]] = []
    for _, r in grouped.iterrows():
        exp = max(float(r["total_exposure"]), 1e-9)
        rows.append(
            {
                "bucket": int(r["bucket"]),
                "policy_count": int(r["policy_count"]),
                "avg_ratio": round(float(r["avg_ratio"]), 4),
                "actual_pure_premium": round(float(r["actual_amount"]) / exp, 2),
                "glm_pure_premium": round(float(r["glm_amount"]) / exp, 2),
                "xgb_pure_premium": round(float(r["xgb_amount"]) / exp, 2),
            }
        )
    return rows


def _build_frequency_models(n_train: int, seed: int = RANDOM_SEED) -> dict[str, Pipeline]:
    max_samples = min(1.0, 150_000 / max(n_train, 1))
    rf_max_samples = max_samples if max_samples < 1.0 else None
    rf_min_leaf = min(50, max(5, int(n_train * 0.01)))
    xgb_min_child = min(50, max(1, int(n_train * 0.005)))
    return {
        "glm_poisson": Pipeline(
            steps=[
                ("prep", build_linear_preprocessor()),
                ("model", PoissonRegressor(alpha=1e-4, max_iter=500)),
            ]
        ),
        "random_forest": Pipeline(
            steps=[
                ("prep", build_tree_preprocessor()),
                (
                    "model",
                    RandomForestRegressor(
                        n_estimators=80,
                        max_depth=12,
                        min_samples_leaf=rf_min_leaf,
                        max_samples=rf_max_samples,
                        n_jobs=-1,
                        random_state=seed,
                    ),
                ),
            ]
        ),
        "xgboost_poisson": Pipeline(
            steps=[
                ("prep", build_tree_preprocessor()),
                (
                    "model",
                    XGBRegressor(
                        objective="count:poisson",
                        n_estimators=250,
                        max_depth=6,
                        learning_rate=0.05,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        min_child_weight=xgb_min_child,
                        reg_lambda=2.0,
                        tree_method="hist",
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def _build_severity_models(n_sev_train: int, seed: int = RANDOM_SEED) -> dict[str, Pipeline]:
    rf_min_leaf = min(30, max(3, int(n_sev_train * 0.01)))
    xgb_min_child = min(20, max(1, int(n_sev_train * 0.01)))
    return {
        "glm_gamma": Pipeline(
            steps=[
                ("prep", build_linear_preprocessor()),
                ("model", GammaRegressor(alpha=1e-2, max_iter=500)),
            ]
        ),
        "random_forest_log": Pipeline(
            steps=[
                ("prep", build_tree_preprocessor()),
                (
                    "model",
                    TransformedTargetRegressor(
                        regressor=RandomForestRegressor(
                            n_estimators=100,
                            max_depth=10,
                            min_samples_leaf=rf_min_leaf,
                            n_jobs=-1,
                            random_state=seed,
                        ),
                        func=np.log1p,
                        inverse_func=np.expm1,
                    ),
                ),
            ]
        ),
        "xgboost_gamma": Pipeline(
            steps=[
                ("prep", build_tree_preprocessor()),
                (
                    "model",
                    XGBRegressor(
                        objective="reg:gamma",
                        n_estimators=200,
                        max_depth=4,
                        learning_rate=0.05,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        min_child_weight=xgb_min_child,
                        reg_lambda=5.0,
                        tree_method="hist",
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "xgboost_gamma_capped": Pipeline(
            steps=[
                ("prep", build_tree_preprocessor()),
                (
                    "model",
                    XGBRegressor(
                        objective="reg:gamma",
                        n_estimators=200,
                        max_depth=4,
                        learning_rate=0.05,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        min_child_weight=xgb_min_child,
                        reg_lambda=5.0,
                        tree_method="hist",
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def _build_tweedie_models(n_train: int, seed: int = RANDOM_SEED) -> dict[str, Pipeline]:
    xgb_min_child = min(50, max(1, int(n_train * 0.005)))
    return {
        "glm_tweedie": Pipeline(
            steps=[
                ("prep", build_linear_preprocessor()),
                ("model", TweedieRegressor(power=TWEEDIE_POWER, alpha=1e-2, max_iter=500)),
            ]
        ),
        "xgboost_tweedie": Pipeline(
            steps=[
                ("prep", build_tree_preprocessor()),
                (
                    "model",
                    XGBRegressor(
                        objective="reg:tweedie",
                        tweedie_variance_power=TWEEDIE_POWER,
                        n_estimators=250,
                        max_depth=6,
                        learning_rate=0.05,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        min_child_weight=xgb_min_child,
                        reg_lambda=2.0,
                        tree_method="hist",
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def _evaluate_frequency(
    model: Pipeline,
    X_test: pd.DataFrame,
    y_rate_test: np.ndarray,
    claim_count_test: np.ndarray,
    exposure_test: np.ndarray,
    has_claim_test: np.ndarray,
) -> tuple[dict[str, float], np.ndarray]:
    pred_rate = np.clip(np.asarray(model.predict(X_test), dtype=float), 1e-6, None)
    pred_claims = pred_rate * exposure_test
    prob_claim = 1.0 - np.exp(-pred_claims)

    roc_auc = float(roc_auc_score(has_claim_test, prob_claim))
    metrics = {
        "poisson_deviance": float(
            mean_poisson_deviance(y_rate_test, pred_rate, sample_weight=exposure_test)
        ),
        "rmse": float(root_mean_squared_error(claim_count_test, pred_claims)),
        "mae": float(mean_absolute_error(claim_count_test, pred_claims)),
        "pr_auc": float(average_precision_score(has_claim_test, prob_claim)),
        "roc_auc": roc_auc,
        "gini": float(2.0 * roc_auc - 1.0),
        "mean_pred_rate": float(np.average(pred_rate, weights=exposure_test)),
        "mean_actual_rate": float(np.average(y_rate_test, weights=exposure_test)),
    }
    return metrics, pred_rate


def _evaluate_severity(
    model: Pipeline,
    X_test: pd.DataFrame,
    y_sev_test: np.ndarray,
    weight_test: np.ndarray,
) -> tuple[dict[str, float], np.ndarray]:
    pred_sev = np.clip(np.asarray(model.predict(X_test), dtype=float), 1.0, None)
    metrics = {
        "gamma_deviance": float(mean_gamma_deviance(y_sev_test, pred_sev, sample_weight=weight_test)),
        "rmse": float(root_mean_squared_error(y_sev_test, pred_sev)),
        "mae": float(mean_absolute_error(y_sev_test, pred_sev)),
        "median_ae": float(median_absolute_error(y_sev_test, pred_sev)),
        "mean_pred_sev": float(np.average(pred_sev, weights=weight_test)),
        "mean_actual_sev": float(np.average(y_sev_test, weights=weight_test)),
    }
    return metrics, pred_sev


def _compute_decile_lift(
    exposure: np.ndarray,
    actual_claim_amount: np.ndarray,
    pred_pure_premium: np.ndarray,
    n_deciles: int = 10,
) -> list[dict[str, float | int]]:
    temp = pd.DataFrame(
        {
            "exposure": exposure,
            "actual_amount": actual_claim_amount,
            "pred_pp": pred_pure_premium,
            "pred_amount": pred_pure_premium * exposure,
        }
    )
    ranks = temp["pred_pp"].rank(method="first")
    temp["decile"] = pd.qcut(ranks, q=n_deciles, labels=False) + 1
    grouped = (
        temp.groupby("decile", as_index=False)
        .agg(
            policy_count=("exposure", "count"),
            total_exposure=("exposure", "sum"),
            actual_amount=("actual_amount", "sum"),
            pred_amount=("pred_amount", "sum"),
        )
        .sort_values("decile")
    )
    grouped["actual_pure_premium"] = grouped["actual_amount"] / grouped["total_exposure"]
    grouped["pred_pure_premium"] = grouped["pred_amount"] / grouped["total_exposure"]

    rows: list[dict[str, float | int]] = []
    for _, r in grouped.iterrows():
        rows.append(
            {
                "decile": int(r["decile"]),
                "policy_count": int(r["policy_count"]),
                "total_exposure": round(float(r["total_exposure"]), 2),
                "actual_pure_premium": round(float(r["actual_pure_premium"]), 2),
                "pred_pure_premium": round(float(r["pred_pure_premium"]), 2),
            }
        )
    return rows


def _combined_metrics(
    actual_amount: np.ndarray,
    pred_pure_premium: np.ndarray,
    exposure: np.ndarray,
) -> dict[str, float]:
    pred_pp = np.clip(pred_pure_premium, 1e-4, None)
    pred_amount = pred_pp * exposure
    actual_pp = actual_amount / np.maximum(exposure, 1e-9)
    actual_total = float(actual_amount.sum())
    pred_total = float(pred_amount.sum())
    return {
        "actual_total_claim": round(actual_total, 2),
        "predicted_total_claim": round(pred_total, 2),
        "actual_to_expected_ratio": float(actual_total / pred_total) if pred_total > 0 else 0.0,
        "tweedie_deviance": float(
            mean_tweedie_deviance(actual_pp, pred_pp, power=TWEEDIE_POWER, sample_weight=exposure)
        ),
        "normalized_gini": compute_normalized_gini(actual_amount, pred_pp, exposure),
        "rmse": float(root_mean_squared_error(actual_amount, pred_amount)),
        "mae": float(mean_absolute_error(actual_amount, pred_amount)),
    }


def _run_cv_stability(
    train_df: pd.DataFrame,
    n_splits: int = 5,
    seed: int = RANDOM_SEED,
) -> dict[str, dict[str, float | int]]:
    """Run StratifiedKFold CV strictly inside train_df to report mean +/- std stability."""
    if n_splits < 2:
        return {}
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    X_all = train_df[FEATURE_COLUMNS]
    y_rate_all = (train_df["claim_count"] / train_df["exposure"]).to_numpy(dtype=float)
    w_all = train_df["exposure"].to_numpy(dtype=float)
    y_bin_all = train_df["has_claim"].to_numpy(dtype=int)
    xgb_min_child = min(50, max(1, int(len(train_df) * 0.8 * 0.005)))

    records: dict[str, dict[str, list[float]]] = {
        "glm_poisson": {"poisson_deviance": [], "roc_auc": []},
        "xgboost_poisson": {"poisson_deviance": [], "roc_auc": []},
    }

    for tr_idx, va_idx in skf.split(X_all, y_bin_all):
        X_tr, X_va = X_all.iloc[tr_idx], X_all.iloc[va_idx]
        yr_tr, yr_va = y_rate_all[tr_idx], y_rate_all[va_idx]
        w_tr, w_va = w_all[tr_idx], w_all[va_idx]
        yb_va = y_bin_all[va_idx]

        glm = Pipeline(
            steps=[
                ("prep", build_linear_preprocessor()),
                ("model", PoissonRegressor(alpha=1e-4, max_iter=300)),
            ]
        )
        glm.fit(X_tr, yr_tr, model__sample_weight=w_tr)
        glm_pred = np.clip(glm.predict(X_va), 1e-6, None)
        records["glm_poisson"]["poisson_deviance"].append(
            float(mean_poisson_deviance(yr_va, glm_pred, sample_weight=w_va))
        )
        records["glm_poisson"]["roc_auc"].append(
            float(roc_auc_score(yb_va, 1.0 - np.exp(-glm_pred * w_va)))
        )

        xgb = Pipeline(
            steps=[
                ("prep", build_tree_preprocessor()),
                (
                    "model",
                    XGBRegressor(
                        objective="count:poisson",
                        n_estimators=120,
                        max_depth=6,
                        learning_rate=0.06,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        min_child_weight=xgb_min_child,
                        reg_lambda=2.0,
                        tree_method="hist",
                        random_state=seed,
                        n_jobs=-1,
                    ),
                ),
            ]
        )
        xgb.fit(X_tr, yr_tr, model__sample_weight=w_tr)
        xgb_pred = np.clip(xgb.predict(X_va), 1e-6, None)
        records["xgboost_poisson"]["poisson_deviance"].append(
            float(mean_poisson_deviance(yr_va, xgb_pred, sample_weight=w_va))
        )
        records["xgboost_poisson"]["roc_auc"].append(
            float(roc_auc_score(yb_va, 1.0 - np.exp(-xgb_pred * w_va)))
        )

    summary: dict[str, dict[str, float | int]] = {}
    for model_name, vals in records.items():
        summary[model_name] = {
            "n_splits": n_splits,
            "poisson_deviance_mean": round(float(np.mean(vals["poisson_deviance"])), 5),
            "poisson_deviance_std": round(float(np.std(vals["poisson_deviance"])), 5),
            "roc_auc_mean": round(float(np.mean(vals["roc_auc"])), 5),
            "roc_auc_std": round(float(np.std(vals["roc_auc"])), 5),
        }
    return summary


def _write_modeling_report(report_path: Path, results: dict) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    meta = results["metadata"]
    freq_m = results["frequency_models"]
    sev_m = results["severity_models"]
    comb = results["combined_pure_premium"]
    lift = results["decile_lift_xgboost"]
    ll = results["large_loss_audit"]
    cv = results.get("cv_stability", {})

    d1 = lift[0]["actual_pure_premium"]
    d10 = lift[-1]["actual_pure_premium"]
    lift_ratio = f"{d10 / d1:.2f}x" if d1 > 0 else "ölçülmedi"

    lines = [
        "# Faz 2 Modelleme & XAI Doğrulama Raporu (v1.1)",
        "",
        "## 1. Eğitim / Test Ayrımı (Veri Sızıntısız)",
        "",
        "| Metrik | Değer |",
        "|---|---:|",
        f"| Toplam Poliçe | {meta['total_policies']:,} |",
        f"| Eğitim Seti (80%) | {meta['train_policies']:,} |",
        f"| Test Seti (20%) | {meta['test_policies']:,} |",
        f"| Şiddet Eğitim Seti (`claim_amount > 0`) | {meta['sev_train_rows']:,} |",
        f"| Şiddet Test Seti (`claim_amount > 0`) | {meta['sev_test_rows']:,} |",
        f"| Özellik Sayısı | {len(meta['features'])} |",
        f"| Büyük Hasar Kırpma Eşiği | €{ll['large_loss_cap']:,.0f} |",
        f"| Eğitim Seti Büyük Hasar Sayısı / Yükleme | {ll['large_loss_count_train']:,} / `{ll['large_loss_loading']:.4f}x` |",
        f"| Eğitim Seti Balance Kalibrasyon Faktörü | `{ll['xgb_two_stage_balance_factor']:.4f}x` |",
        f"| Seed | {meta['random_seed']} |",
        "",
        "> Tüm ön işleme adımları (`StandardScaler`, `OneHotEncoder`), büyük hasar yükleme faktörü ve balance kalibrasyon çarpanı yalnızca eğitim setinde `fit` edilmiştir; `policy_id` kesişimi `0` olarak doğrulanmıştır.",
        "",
        "## 2. Frekans Modelleri (`target = claim_count / exposure`, weight=`exposure`)",
        "",
        "| Model | Poisson Deviance | RMSE | MAE | PR-AUC | ROC-AUC | Gini |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, m in freq_m.items():
        lines.append(
            f"| `{name}` | {m['poisson_deviance']:.5f} | {m['rmse']:.5f} | {m['mae']:.5f} "
            f"| {m['pr_auc']:.5f} | {m['roc_auc']:.5f} | {m['gini']:.5f} |"
        )

    lines.extend([
        "",
        "## 3. Şiddet Modelleri (`target = claim_amount / claim_count`, weight=`claim_count`)",
        "",
        "| Model | Gamma Deviance | RMSE | MAE | Median AE | Ort. Tahmin | Ort. Gerçek |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for name, m in sev_m.items():
        lines.append(
            f"| `{name}` | {m['gamma_deviance']:.5f} | {m['rmse']:,.2f} | {m['mae']:,.2f} "
            f"| {m['median_ae']:,.2f} | {m['mean_pred_sev']:,.2f} | {m['mean_actual_sev']:,.2f} |"
        )

    lines.extend([
        "",
        "## 4. Bileşik Saf Prim Karşılaştırması, Tweedie & Decile Lift (Test Seti)",
        "",
        "| Portföy Modeli | Gerçek Toplam Hasar | Tahmini Toplam Hasar | A/E Oranı | Tweedie Dev. | Norm. Gini | MAE | RMSE |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for name, m in comb.items():
        lines.append(
            f"| `{name}` | {m['actual_total_claim']:,.2f} | {m['predicted_total_claim']:,.2f} "
            f"| {m['actual_to_expected_ratio']:.4f} | {m['tweedie_deviance']:.4f} "
            f"| {m['normalized_gini']:.4f} | {m['mae']:,.2f} | {m['rmse']:,.2f} |"
        )

    lines.extend([
        "",
        f"**XGBoost Decile 10 / Decile 1 Lift Oranı:** `{lift_ratio}`",
        "",
        "| Risk Dilimi (Decile) | Poliçe | Toplam Exposure | Gerçek Saf Prim | Tahmini Saf Prim |",
        "|---:|---:|---:|---:|---:|",
    ])
    for row in lift:
        lines.append(
            f"| {row['decile']} | {row['policy_count']:,} | {row['total_exposure']:,.2f} "
            f"| {row['actual_pure_premium']:,.2f} | {row['pred_pure_premium']:,.2f} |"
        )

    if cv:
        lines.extend([
            "",
            "### 5-Fold Çapraz Doğrulama Kararlılığı (Eğitim Seti İçi)",
            "",
            "| Model | Fold | Poisson Deviance (mean ± std) | ROC-AUC (mean ± std) |",
            "|---|---:|---:|---:|",
        ])
        for name, c in cv.items():
            lines.append(
                f"| `{name}` | {c['n_splits']} | {c['poisson_deviance_mean']:.5f} ± {c['poisson_deviance_std']:.5f} "
                f"| {c['roc_auc_mean']:.5f} ± {c['roc_auc_std']:.5f} |"
            )

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def train_all_models(
    df: pd.DataFrame,
    models_dir: Path = MODELS_DIR,
    report_path: Path | None = None,
    metrics_output_path: Path | None = None,
    n_cv_splits: int = 5,
    seed: int = RANDOM_SEED,
) -> dict:
    """Train, evaluate, calibrate, and persist frequency, severity & Tweedie models."""
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)

    train_df, test_df = split_modeling_data(df, test_size=0.20, seed=seed)
    sev_train = train_df[train_df["claim_amount"] > 0].reset_index(drop=True)
    sev_test = test_df[test_df["claim_amount"] > 0].reset_index(drop=True)

    X_train = train_df[FEATURE_COLUMNS]
    X_test = test_df[FEATURE_COLUMNS]
    y_rate_train = (train_df["claim_count"] / train_df["exposure"]).to_numpy(dtype=float)
    y_rate_test = (test_df["claim_count"] / test_df["exposure"]).to_numpy(dtype=float)
    y_pp_train = (train_df["claim_amount"] / train_df["exposure"]).to_numpy(dtype=float)
    w_train = train_df["exposure"].to_numpy(dtype=float)
    w_test = test_df["exposure"].to_numpy(dtype=float)
    claim_count_test = test_df["claim_count"].to_numpy(dtype=float)
    has_claim_test = test_df["has_claim"].to_numpy(dtype=int)

    # 1. Frequency models
    freq_models = _build_frequency_models(len(train_df), seed=seed)
    freq_metrics: dict[str, dict[str, float]] = {}
    freq_preds: dict[str, np.ndarray] = {}
    freq_filename_map = {
        "glm_poisson": "freq_glm.joblib",
        "random_forest": "freq_rf.joblib",
        "xgboost_poisson": "freq_xgboost.joblib",
    }

    for name, pipe in freq_models.items():
        pipe.fit(X_train, y_rate_train, model__sample_weight=w_train)
        metrics, pred_rate = _evaluate_frequency(
            pipe, X_test, y_rate_test, claim_count_test, w_test, has_claim_test
        )
        freq_metrics[name] = metrics
        freq_preds[name] = pred_rate
        joblib.dump(pipe, models_dir / freq_filename_map[name])

    # 2. Severity models (including Large-Loss Capped XGBoost)
    X_sev_train = sev_train[FEATURE_COLUMNS]
    X_sev_test = sev_test[FEATURE_COLUMNS]
    y_sev_train = (sev_train["claim_amount"] / sev_train["claim_count"]).to_numpy(dtype=float)
    y_sev_test = (sev_test["claim_amount"] / sev_test["claim_count"]).to_numpy(dtype=float)
    sw_train = sev_train["claim_count"].to_numpy(dtype=float)
    sw_test = sev_test["claim_count"].to_numpy(dtype=float)

    y_sev_train_capped = np.minimum(y_sev_train, LARGE_LOSS_CAP)
    large_loss_mask = y_sev_train > LARGE_LOSS_CAP
    large_loss_count = int(np.sum(large_loss_mask))
    total_sev_train = float(np.sum(y_sev_train * sw_train))
    total_sev_train_capped = float(np.sum(y_sev_train_capped * sw_train))
    large_loss_loading = float(total_sev_train / max(total_sev_train_capped, 1e-6))

    sev_models = _build_severity_models(len(sev_train), seed=seed)
    sev_metrics: dict[str, dict[str, float]] = {}
    sev_filename_map = {
        "glm_gamma": "sev_glm.joblib",
        "random_forest_log": "sev_rf.joblib",
        "xgboost_gamma": "sev_xgboost.joblib",
        "xgboost_gamma_capped": "sev_xgboost_capped.joblib",
    }

    for name, pipe in sev_models.items():
        if isinstance(pipe.named_steps["model"], TransformedTargetRegressor):
            pipe.fit(X_sev_train, y_sev_train)
        elif name == "xgboost_gamma_capped":
            pipe.fit(X_sev_train, y_sev_train_capped, model__sample_weight=sw_train)
        else:
            pipe.fit(X_sev_train, y_sev_train, model__sample_weight=sw_train)
        metrics, _ = _evaluate_severity(pipe, X_sev_test, y_sev_test, sw_test)
        sev_metrics[name] = metrics
        joblib.dump(pipe, models_dir / sev_filename_map[name])

    # 3. Single-stage Tweedie pure-premium models
    tweedie_models = _build_tweedie_models(len(train_df), seed=seed)
    tweedie_preds_test: dict[str, np.ndarray] = {}
    tweedie_filename_map = {
        "glm_tweedie": "pp_tweedie_glm.joblib",
        "xgboost_tweedie": "pp_tweedie_xgboost.joblib",
    }
    for name, pipe in tweedie_models.items():
        pipe.fit(X_train, y_pp_train, model__sample_weight=w_train)
        tweedie_preds_test[name] = np.clip(np.asarray(pipe.predict(X_test), dtype=float), 1e-4, None)
        joblib.dump(pipe, models_dir / tweedie_filename_map[name])

    # 4. Train-only Balance Calibration Factor for Two-Stage XGBoost
    train_xgb_freq = np.clip(freq_models["xgboost_poisson"].predict(X_train), 1e-6, None)
    train_xgb_sev_cap = np.clip(sev_models["xgboost_gamma_capped"].predict(X_train), 1.0, None) * large_loss_loading
    train_pred_amount = train_xgb_freq * train_xgb_sev_cap * w_train
    train_actual_amount = train_df["claim_amount"].to_numpy(dtype=float)
    balance_factor = float(np.sum(train_actual_amount) / max(np.sum(train_pred_amount), 1e-6))

    # 5. Evaluate 5 portfolio pure-premium contenders on held-out test set
    actual_amount_test = test_df["claim_amount"].to_numpy(dtype=float)
    glm_pp_test = freq_preds["glm_poisson"] * np.clip(sev_models["glm_gamma"].predict(X_test), 1.0, None)
    xgb_pp_test = freq_preds["xgboost_poisson"] * np.clip(sev_models["xgboost_gamma"].predict(X_test), 1.0, None)
    xgb_cal_pp_test = (
        freq_preds["xgboost_poisson"]
        * np.clip(sev_models["xgboost_gamma_capped"].predict(X_test), 1.0, None)
        * large_loss_loading
        * balance_factor
    )
    glm_tw_pp_test = tweedie_preds_test["glm_tweedie"]
    xgb_tw_pp_test = tweedie_preds_test["xgboost_tweedie"]

    combined = {
        "GLM Baseline (Poisson x Gamma)": _combined_metrics(actual_amount_test, glm_pp_test, w_test),
        "XGBoost (Poisson x Gamma)": _combined_metrics(actual_amount_test, xgb_pp_test, w_test),
        "XGBoost Calibrated (Large-Loss + Balance)": _combined_metrics(
            actual_amount_test, xgb_cal_pp_test, w_test
        ),
        "GLM Tweedie (p=1.5)": _combined_metrics(actual_amount_test, glm_tw_pp_test, w_test),
        "XGBoost Tweedie (p=1.5)": _combined_metrics(actual_amount_test, xgb_tw_pp_test, w_test),
    }

    decile_lift = _compute_decile_lift(w_test, actual_amount_test, xgb_pp_test, n_deciles=10)
    double_lift = _compute_double_lift(w_test, actual_amount_test, glm_pp_test, xgb_pp_test, n_buckets=10)
    lorenz_curves = {
        "GLM Baseline": _compute_lorenz_points(actual_amount_test, glm_pp_test, w_test),
        "XGBoost Two-Stage": _compute_lorenz_points(actual_amount_test, xgb_pp_test, w_test),
        "XGBoost Tweedie": _compute_lorenz_points(actual_amount_test, xgb_tw_pp_test, w_test),
    }

    cv_stability = _run_cv_stability(train_df, n_splits=n_cv_splits, seed=seed)

    results = {
        "metadata": {
            "total_policies": len(df),
            "train_policies": len(train_df),
            "test_policies": len(test_df),
            "sev_train_rows": len(sev_train),
            "sev_test_rows": len(sev_test),
            "features": FEATURE_COLUMNS,
            "random_seed": int(seed),
            "tweedie_power": TWEEDIE_POWER,
        },
        "large_loss_audit": {
            "large_loss_cap": LARGE_LOSS_CAP,
            "large_loss_count_train": large_loss_count,
            "large_loss_share_train": round(float(large_loss_count / max(len(sev_train), 1)), 5),
            "large_loss_loading": round(large_loss_loading, 6),
            "xgb_two_stage_balance_factor": round(balance_factor, 6),
        },
        "frequency_models": freq_metrics,
        "severity_models": sev_metrics,
        "combined_pure_premium": combined,
        "decile_lift_xgboost": decile_lift,
        "double_lift_glm_vs_xgb": double_lift,
        "lorenz_curves": lorenz_curves,
        "cv_stability": cv_stability,
    }

    metrics_json = json.dumps(results, indent=2)
    (models_dir / "model_metrics.json").write_text(metrics_json, encoding="utf-8")
    if metrics_output_path is not None:
        metrics_output_path = Path(metrics_output_path)
        metrics_output_path.parent.mkdir(parents=True, exist_ok=True)
        metrics_output_path.write_text(metrics_json, encoding="utf-8")

    if report_path is not None:
        _write_modeling_report(Path(report_path), results)

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Train leakage-free insurance pricing models")
    parser.add_argument("--input", type=str, default=str(MODELING_DATASET_PATH))
    parser.add_argument("--models-dir", type=str, default=str(MODELS_DIR))
    parser.add_argument("--report", type=str, default=str(REPORTS_DIR / "faz2_modeling_report.md"))
    parser.add_argument("--cv-splits", type=int, default=5)
    parser.add_argument("--fast-synthetic", action="store_true")
    args = parser.parse_args()

    if args.fast_synthetic:
        freq_df, sev_df = generate_synthetic_mtpl(n_policies=SYNTHETIC_DEFAULT_N, seed=RANDOM_SEED)
        df, _ = clean_and_enrich(freq_df, sev_df)
    else:
        df = pd.read_parquet(Path(args.input))

    results = train_all_models(
        df=df,
        models_dir=Path(args.models_dir),
        report_path=Path(args.report) if args.report else None,
        metrics_output_path=REPORTS_DIR / "model_metrics.json" if not args.fast_synthetic else None,
        n_cv_splits=args.cv_splits,
    )
    print(f"Training complete: {results['metadata']['train_policies']:,} train / {results['metadata']['test_policies']:,} test policies.")
    for name, m in results["combined_pure_premium"].items():
        print(
            f"  PP   [{name}] -> A/E: {m['actual_to_expected_ratio']:.4f}, "
            f"TweedieDev: {m['tweedie_deviance']:.4f}, Gini: {m['normalized_gini']:.4f}"
        )


if __name__ == "__main__":
    main()
