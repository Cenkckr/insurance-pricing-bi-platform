"""SHAP Explainable AI (XAI) analysis and publication-grade figure generation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.pipeline import Pipeline

from src.config import (
    FEATURE_COLUMNS,
    FIGURES_DIR,
    MODELING_DATASET_PATH,
    MODELS_DIR,
    RANDOM_SEED,
    REPORTS_DIR,
)
from src.train import split_modeling_data


def clean_feature_names(raw_names: list[str]) -> list[str]:
    """Strip ColumnTransformer prefixes ('num__', 'cat__') for clean plotting."""
    cleaned: list[str] = []
    for name in raw_names:
        if "__" in name:
            cleaned.append(name.split("__", 1)[1])
        else:
            cleaned.append(name)
    return cleaned


def compute_tree_shap(
    pipeline: Pipeline,
    X_sample: pd.DataFrame,
) -> tuple[np.ndarray, float, np.ndarray, list[str]]:
    """Compute SHAP values for a fitted sklearn Pipeline wrapping a tree regressor."""
    prep = pipeline.named_steps["prep"]
    model = pipeline.named_steps["model"]
    X_trans = prep.transform(X_sample)
    if hasattr(X_trans, "toarray"):
        X_trans = X_trans.toarray()
    X_trans = np.asarray(X_trans, dtype=np.float32)
    feature_names = clean_feature_names(list(prep.get_feature_names_out()))

    try:
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(X_trans)
        base_val = explainer.expected_value
    except (ValueError, TypeError, RuntimeError):
        # Fallback for newer XGBoost/SHAP version metadata edge cases
        bg = X_trans[: min(100, len(X_trans))]
        explainer = shap.Explainer(model.predict, bg, feature_names=feature_names)
        exp = explainer(X_trans)
        shap_vals = exp.values
        base_val = float(np.mean(exp.base_values))

    shap_arr = np.asarray(shap_vals, dtype=float)
    base_scalar = float(np.asarray(base_val).reshape(-1)[0])
    return shap_arr, base_scalar, X_trans, feature_names


def explain_single_policy(
    pipeline: Pipeline,
    policy_df: pd.DataFrame,
) -> tuple[pd.DataFrame, float]:
    """Return sorted local SHAP contribution table and base value for one policy row."""
    shap_arr, base_val, X_trans, feature_names = compute_tree_shap(pipeline, policy_df[FEATURE_COLUMNS])
    row_shap = shap_arr[0]
    row_val = X_trans[0]
    df_out = pd.DataFrame(
        {
            "feature": feature_names,
            "feature_value": row_val,
            "shap_value": row_shap,
            "abs_shap": np.abs(row_shap),
        }
    ).sort_values("abs_shap", ascending=False)
    return df_out.reset_index(drop=True), base_val


def _top_features_table(shap_vals: np.ndarray, feature_names: list[str], top_k: int = 10) -> list[dict]:
    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    order = np.argsort(mean_abs)[::-1][:top_k]
    return [
        {"feature": feature_names[int(i)], "mean_abs_shap": round(float(mean_abs[int(i)]), 6)}
        for i in order
    ]


def _plot_bar_importance(
    shap_vals: np.ndarray,
    feature_names: list[str],
    title: str,
    out_path: Path,
    top_k: int = 15,
    color: str = "#1f77b4",
) -> None:
    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    order = np.argsort(mean_abs)[-top_k:]
    labels = [feature_names[int(i)] for i in order]
    values = [float(mean_abs[int(i)]) for i in order]

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(labels, values, color=color, edgecolor="none", alpha=0.9)
    ax.set_xlabel("Ortalama |SHAP| Değeri")
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_decile_lift(metrics_path: Path, out_path: Path) -> None:
    if not metrics_path.exists():
        return
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    lift_rows = data.get("decile_lift_xgboost", [])
    if not lift_rows:
        return
    deciles = [int(r["decile"]) for r in lift_rows]
    actual = [float(r["actual_pure_premium"]) for r in lift_rows]
    pred = [float(r["pred_pure_premium"]) for r in lift_rows]

    x = np.arange(len(deciles))
    width = 0.38
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar(x - width / 2, actual, width, label="Gerçek Saf Prim", color="#1f77b4")
    ax.bar(x + width / 2, pred, width, label="XGBoost Tahmini Saf Prim", color="#ff7f0e")
    ax.set_xticks(x)
    ax.set_xticklabels([f"D{d}" for d in deciles])
    ax.set_xlabel("Tahmini Risk Dilimi (Decile)")
    ax.set_ylabel("Saf Prim (Tutar / Exposure)")
    ax.set_title("XGBoost Bileşik Saf Prim — Decile Lift (Test Seti)", fontsize=12, fontweight="bold")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_double_lift(metrics_path: Path, out_path: Path) -> None:
    if not metrics_path.exists():
        return
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    rows = data.get("double_lift_glm_vs_xgb", [])
    if not rows:
        return
    buckets = [int(r["bucket"]) for r in rows]
    actual = [float(r["actual_pure_premium"]) for r in rows]
    glm_p = [float(r["glm_pure_premium"]) for r in rows]
    xgb_p = [float(r["xgb_pure_premium"]) for r in rows]

    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(buckets, actual, marker="o", linewidth=2.4, color="#0f2942", label="Gerçek Saf Prim")
    ax.plot(buckets, xgb_p, marker="s", linewidth=2.0, linestyle="--", color="#1f9d8b", label="XGBoost (Two-Stage)")
    ax.plot(buckets, glm_p, marker="^", linewidth=2.0, linestyle=":", color="#d95f02", label="GLM Baseline")
    ax.set_xticks(buckets)
    ax.set_xticklabels([f"B{b}" for b in buckets])
    ax.set_xlabel("Sıralama Sepeti (XGBoost / GLM Oranı — Düşükten Yükseğe)")
    ax.set_ylabel("Saf Prim (€ / Exposure)")
    ax.set_title("Double-Lift Chart: XGBoost vs GLM Baseline (Test Seti)", fontsize=12, fontweight="bold")
    ax.legend(frameon=True, facecolor="white")
    ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_lorenz_gini(metrics_path: Path, out_path: Path) -> None:
    if not metrics_path.exists():
        return
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    curves = data.get("lorenz_curves", {})
    combined = data.get("combined_pure_premium", {})
    if not curves:
        return

    style_map = {
        "GLM Baseline": ("#d95f02", ":", combined.get("GLM Baseline (Poisson x Gamma)", {}).get("normalized_gini", 0.0)),
        "XGBoost Two-Stage": ("#1d6fa5", "-", combined.get("XGBoost (Poisson x Gamma)", {}).get("normalized_gini", 0.0)),
        "XGBoost Tweedie": ("#1f9d8b", "--", combined.get("XGBoost Tweedie (p=1.5)", {}).get("normalized_gini", 0.0)),
    }

    fig, ax = plt.subplots(figsize=(8.5, 6.2))
    ax.plot([0, 1], [0, 1], color="#94a3b8", linestyle="-.", linewidth=1.2, label="Rastgele Sıralama (Gini = 0.000)")
    for label, pts in curves.items():
        if not pts:
            continue
        xs = [float(p["exposure_share"]) for p in pts]
        ys = [float(p["loss_share"]) for p in pts]
        color, ls, gini_val = style_map.get(label, ("#0f2942", "-", 0.0))
        ax.plot(xs, ys, color=color, linestyle=ls, linewidth=2.2, label=f"{label} (Norm. Gini = {gini_val:.3f})")

    ax.set_xlabel("Kümülatif Maruziyet Payı (Exposure Share)")
    ax.set_ylabel("Kümülatif Gerçek Hasar Payı (Loss Share)")
    ax.set_title("Aktüeryal Lorenz Eğrileri & Normalize Gini (Test Seti)", fontsize=12, fontweight="bold")
    ax.legend(loc="upper left", frameon=True, facecolor="white")
    ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _append_xai_section(
    report_path: Path,
    freq_top: list[dict],
    sev_top: list[dict],
    n_freq: int,
    n_sev: int,
) -> None:
    if not report_path.exists():
        return
    existing = report_path.read_text(encoding="utf-8")
    marker = "## 5. SHAP Açıklanabilirlik (XAI) Bulguları"
    if marker in existing:
        existing = existing.split(marker, 1)[0].rstrip() + "\n"

    lines = [
        "",
        marker,
        "",
        f"Test setinden deterministik örneklem kullanılarak XGBoost Frekans (`n={n_freq:,}`) ve Şiddet (`n={n_sev:,}`) modelleri üzerinde global/lokal SHAP analizi üretilmiştir.",
        "",
        "### En Etkili 10 Risk Faktörü (Global Ortalama |SHAP|)",
        "",
        "| Sıra | Frekans Özelliği | Ortalama |SHAP| | Şiddet Özelliği | Ortalama |SHAP| |",
        "|---:|---|---:|---|---:|",
    ]
    max_len = max(len(freq_top), len(sev_top))
    for i in range(max_len):
        f_item = freq_top[i] if i < len(freq_top) else {"feature": "-", "mean_abs_shap": 0.0}
        s_item = sev_top[i] if i < len(sev_top) else {"feature": "-", "mean_abs_shap": 0.0}
        lines.append(
            f"| {i + 1} | `{f_item['feature']}` | {f_item['mean_abs_shap']:.5f} "
            f"| `{s_item['feature']}` | {s_item['mean_abs_shap']:.5f} |"
        )

    lines.extend([
        "",
        "### Üretilen Görseller (`reports/figures/`)",
        "- `shap_freq_summary_bar.png` — Frekans XGBoost Global Özellik Önemi",
        "- `shap_freq_beeswarm.png` — Frekans XGBoost SHAP Beeswarm Dağılımı",
        "- `shap_sev_summary_bar.png` — Şiddet XGBoost Global Özellik Önemi",
        "- `shap_local_high_risk_waterfall.png` — Yüksek Riskli Örnek Poliçe Lokal SHAP Waterfall",
        "- `pure_premium_decile_lift.png` — Gerçek vs Tahmini Saf Prim Decile Lift",
        "- `double_lift_glm_vs_xgb.png` — XGBoost vs GLM Double-Lift Karşılaştırması",
        "- `lorenz_gini_curves.png` — Aktüeryal Lorenz Eğrileri & Normalize Gini",
    ])
    report_path.write_text(existing.rstrip() + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def generate_xai_artifacts(
    df: pd.DataFrame,
    models_dir: Path = MODELS_DIR,
    figures_dir: Path = FIGURES_DIR,
    report_path: Path | None = None,
    shap_summary_path: Path | None = None,
    n_shap: int = 2000,
    seed: int = RANDOM_SEED,
) -> dict:
    """Generate global/local SHAP plots, decile lift chart, and top-feature JSON."""
    models_dir = Path(models_dir)
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    _, test_df = split_modeling_data(df, test_size=0.20, seed=seed)
    sev_test = test_df[test_df["claim_amount"] > 0].reset_index(drop=True)

    freq_pipe = joblib.load(models_dir / "freq_xgboost.joblib")
    sev_pipe = joblib.load(models_dir / "sev_xgboost.joblib")

    n_freq = min(n_shap, len(test_df))
    n_sev = min(n_shap, len(sev_test))
    X_freq_sample = test_df[FEATURE_COLUMNS].sample(n=n_freq, random_state=seed).reset_index(drop=True)
    X_sev_sample = sev_test[FEATURE_COLUMNS].sample(n=n_sev, random_state=seed).reset_index(drop=True)

    # 1. Frequency SHAP
    f_shap, f_base, f_X, f_names = compute_tree_shap(freq_pipe, X_freq_sample)
    _plot_bar_importance(
        f_shap,
        f_names,
        f"XGBoost Frekans Modeli — Top 15 SHAP Özellik Önemi (n={n_freq:,})",
        figures_dir / "shap_freq_summary_bar.png",
        color="#1f77b4",
    )

    plt.figure(figsize=(10, 6.5))
    shap.summary_plot(f_shap, f_X, feature_names=f_names, max_display=15, show=False)
    plt.title(f"XGBoost Frekans Modeli — SHAP Beeswarm (n={n_freq:,})", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(figures_dir / "shap_freq_beeswarm.png", dpi=150, bbox_inches="tight")
    plt.close()

    # 2. Local Waterfall for highest predicted frequency risk policy in the sample
    sample_preds = freq_pipe.predict(X_freq_sample)
    high_idx = int(np.argmax(sample_preds))
    explanation = shap.Explanation(
        values=f_shap[high_idx],
        base_values=f_base,
        data=f_X[high_idx],
        feature_names=f_names,
    )
    plt.figure(figsize=(10, 6))
    shap.plots.waterfall(explanation, max_display=12, show=False)
    plt.title("Yüksek Riskli Örnek Poliçe — Lokal SHAP Waterfall (Frekans, Log-Margin)", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(figures_dir / "shap_local_high_risk_waterfall.png", dpi=150, bbox_inches="tight")
    plt.close()

    # 3. Severity SHAP
    s_shap, _, _, s_names = compute_tree_shap(sev_pipe, X_sev_sample)
    _plot_bar_importance(
        s_shap,
        s_names,
        f"XGBoost Şiddet Modeli — Top 15 SHAP Özellik Önemi (n={n_sev:,})",
        figures_dir / "shap_sev_summary_bar.png",
        color="#d95f02",
    )

    # 4. Decile Lift, Double-Lift & Lorenz/Gini Charts
    metrics_json_path = models_dir / "model_metrics.json"
    _plot_decile_lift(metrics_json_path, figures_dir / "pure_premium_decile_lift.png")
    _plot_double_lift(metrics_json_path, figures_dir / "double_lift_glm_vs_xgb.png")
    _plot_lorenz_gini(metrics_json_path, figures_dir / "lorenz_gini_curves.png")

    top_summary = {
        "n_freq_sample": n_freq,
        "n_sev_sample": n_sev,
        "frequency_top_features": _top_features_table(f_shap, f_names, top_k=10),
        "severity_top_features": _top_features_table(s_shap, s_names, top_k=10),
    }
    summary_json = json.dumps(top_summary, indent=2)
    (figures_dir / "shap_top_features.json").write_text(summary_json, encoding="utf-8")
    if shap_summary_path is not None:
        shap_summary_path = Path(shap_summary_path)
        shap_summary_path.parent.mkdir(parents=True, exist_ok=True)
        shap_summary_path.write_text(summary_json, encoding="utf-8")

    if report_path is not None:
        _append_xai_section(
            Path(report_path),
            top_summary["frequency_top_features"],
            top_summary["severity_top_features"],
            n_freq,
            n_sev,
        )

    return top_summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SHAP XAI explanations and figures")
    parser.add_argument("--input", type=str, default=str(MODELING_DATASET_PATH))
    parser.add_argument("--models-dir", type=str, default=str(MODELS_DIR))
    parser.add_argument("--figures-dir", type=str, default=str(FIGURES_DIR))
    parser.add_argument("--report", type=str, default=str(REPORTS_DIR / "faz2_modeling_report.md"))
    parser.add_argument("--n-shap", type=int, default=2000)
    args = parser.parse_args()

    df = pd.read_parquet(Path(args.input))
    summary = generate_xai_artifacts(
        df=df,
        models_dir=Path(args.models_dir),
        figures_dir=Path(args.figures_dir),
        report_path=Path(args.report) if args.report else None,
        shap_summary_path=REPORTS_DIR / "shap_top_features.json",
        n_shap=args.n_shap,
    )
    print(f"SHAP artifacts generated (freq n={summary['n_freq_sample']:,}, sev n={summary['n_sev_sample']:,}).")
    print("Top 3 Frequency features:", [x["feature"] for x in summary["frequency_top_features"][:3]])
    print("Top 3 Severity features:", [x["feature"] for x in summary["severity_top_features"][:3]])


if __name__ == "__main__":
    main()
