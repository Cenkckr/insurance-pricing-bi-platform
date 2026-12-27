"""Leakage-free frequency & severity modeling pipeline (GLM, Random Forest, XGBoost)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import GammaRegressor, PoissonRegressor
from sklearn.metrics import (
    average_precision_score,
    mean_absolute_error,
    mean_gamma_deviance,
    mean_poisson_deviance,
    median_absolute_error,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from src.config import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    MODELING_DATASET_PATH,
    MODELS_DIR,
    NUMERIC_FEATURES,
    RANDOM_SEED,
    REPORTS_DIR,
    SYNTHETIC_DEFAULT_N,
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
    pred_rate: np.ndarray,
    pred_sev: np.ndarray,
    exposure: np.ndarray,
) -> dict[str, float]:
    pred_amount = pred_rate * pred_sev * exposure
    actual_total = float(actual_amount.sum())
    pred_total = float(pred_amount.sum())
    return {
        "actual_total_claim": round(actual_total, 2),
        "predicted_total_claim": round(pred_total, 2),
        "actual_to_expected_ratio": float(actual_total / pred_total) if pred_total > 0 else 0.0,
        "rmse": float(root_mean_squared_error(actual_amount, pred_amount)),
        "mae": float(mean_absolute_error(actual_amount, pred_amount)),
    }


def _write_modeling_report(report_path: Path, results: dict) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    meta = results["metadata"]
    freq_m = results["frequency_models"]
    sev_m = results["severity_models"]
    comb = results["combined_pure_premium"]
    lift = results["decile_lift_xgboost"]

    d1 = lift[0]["actual_pure_premium"]
    d10 = lift[-1]["actual_pure_premium"]
    lift_ratio = f"{d10 / d1:.2f}x" if d1 > 0 else "ölçülmedi"

    lines = [
        "# Faz 2 Modelleme & XAI Doğrulama Raporu",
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
        f"| Seed | {meta['random_seed']} |",
        "",
        "> Tüm ön işleme adımları (`StandardScaler`, `OneHotEncoder`) `sklearn.pipeline.Pipeline` içinde yalnızca eğitim setinde `fit` edilmiştir; `policy_id` kesişimi `0` olarak doğrulanmıştır.",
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
        "## 4. Bileşik Saf Prim Karşılaştırması & Decile Lift (Test Seti)",
        "",
        "| Portföy Modeli | Gerçek Toplam Hasar | Tahmini Toplam Hasar | A/E Oranı | MAE | RMSE |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for name, m in comb.items():
        lines.append(
            f"| `{name}` | {m['actual_total_claim']:,.2f} | {m['predicted_total_claim']:,.2f} "
            f"| {m['actual_to_expected_ratio']:.4f} | {m['mae']:,.2f} | {m['rmse']:,.2f} |"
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

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def train_all_models(
    df: pd.DataFrame,
    models_dir: Path = MODELS_DIR,
    report_path: Path | None = None,
    metrics_output_path: Path | None = None,
    seed: int = RANDOM_SEED,
) -> dict:
    """Train, evaluate, and persist frequency & severity models with strict zero leakage."""
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)

    train_df, test_df = split_modeling_data(df, test_size=0.20, seed=seed)
    sev_train = train_df[train_df["claim_amount"] > 0].reset_index(drop=True)
    sev_test = test_df[test_df["claim_amount"] > 0].reset_index(drop=True)

    X_train = train_df[FEATURE_COLUMNS]
    X_test = test_df[FEATURE_COLUMNS]
    y_rate_train = (train_df["claim_count"] / train_df["exposure"]).to_numpy(dtype=float)
    y_rate_test = (test_df["claim_count"] / test_df["exposure"]).to_numpy(dtype=float)
    w_train = train_df["exposure"].to_numpy(dtype=float)
    w_test = test_df["exposure"].to_numpy(dtype=float)
    claim_count_test = test_df["claim_count"].to_numpy(dtype=float)
    has_claim_test = test_df["has_claim"].to_numpy(dtype=int)

    # Fit & evaluate frequency models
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

    # Fit & evaluate severity models
    X_sev_train = sev_train[FEATURE_COLUMNS]
    X_sev_test = sev_test[FEATURE_COLUMNS]
    y_sev_train = (sev_train["claim_amount"] / sev_train["claim_count"]).to_numpy(dtype=float)
    y_sev_test = (sev_test["claim_amount"] / sev_test["claim_count"]).to_numpy(dtype=float)
    sw_train = sev_train["claim_count"].to_numpy(dtype=float)
    sw_test = sev_test["claim_count"].to_numpy(dtype=float)

    sev_models = _build_severity_models(len(sev_train), seed=seed)
    sev_metrics: dict[str, dict[str, float]] = {}
    sev_filename_map = {
        "glm_gamma": "sev_glm.joblib",
        "random_forest_log": "sev_rf.joblib",
        "xgboost_gamma": "sev_xgboost.joblib",
    }

    for name, pipe in sev_models.items():
        if isinstance(pipe.named_steps["model"], TransformedTargetRegressor):
            pipe.fit(X_sev_train, y_sev_train)
        else:
            pipe.fit(X_sev_train, y_sev_train, model__sample_weight=sw_train)
        metrics, _ = _evaluate_severity(pipe, X_sev_test, y_sev_test, sw_test)
        sev_metrics[name] = metrics
        joblib.dump(pipe, models_dir / sev_filename_map[name])

    # Combined pure premium comparison on full held-out test set
    actual_amount_test = test_df["claim_amount"].to_numpy(dtype=float)
    glm_sev_full = np.clip(sev_models["glm_gamma"].predict(X_test), 1.0, None)
    xgb_sev_full = np.clip(sev_models["xgboost_gamma"].predict(X_test), 1.0, None)

    combined = {
        "GLM Baseline (Poisson x Gamma)": _combined_metrics(
            actual_amount_test, freq_preds["glm_poisson"], glm_sev_full, w_test
        ),
        "XGBoost (Poisson x Gamma)": _combined_metrics(
            actual_amount_test, freq_preds["xgboost_poisson"], xgb_sev_full, w_test
        ),
    }

    xgb_pp_test = freq_preds["xgboost_poisson"] * xgb_sev_full
    decile_lift = _compute_decile_lift(w_test, actual_amount_test, xgb_pp_test, n_deciles=10)

    results = {
        "metadata": {
            "total_policies": len(df),
            "train_policies": len(train_df),
            "test_policies": len(test_df),
            "sev_train_rows": len(sev_train),
            "sev_test_rows": len(sev_test),
            "features": FEATURE_COLUMNS,
            "random_seed": int(seed),
        },
        "frequency_models": freq_metrics,
        "severity_models": sev_metrics,
        "combined_pure_premium": combined,
        "decile_lift_xgboost": decile_lift,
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
    )
    print(f"Training complete: {results['metadata']['train_policies']:,} train / {results['metadata']['test_policies']:,} test policies.")
    for name, m in results["frequency_models"].items():
        print(f"  Freq [{name}] -> PoissonDev: {m['poisson_deviance']:.5f}, ROC-AUC: {m['roc_auc']:.5f}, PR-AUC: {m['pr_auc']:.5f}")
    for name, m in results["severity_models"].items():
        print(f"  Sev  [{name}] -> GammaDev: {m['gamma_deviance']:.5f}, MAE: {m['mae']:.2f}, RMSE: {m['rmse']:.2f}")


if __name__ == "__main__":
    main()
