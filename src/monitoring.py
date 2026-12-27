"""Model governance, PSI/CSI drift monitoring, segment calibration & SIU fraud triage."""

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
from sklearn.ensemble import IsolationForest

from src.config import (
    FEATURE_COLUMNS,
    FIGURES_DIR,
    MODELING_DATASET_PATH,
    MODELS_DIR,
    NUMERIC_FEATURES,
    PSI_AMBER_THRESHOLD,
    PSI_RED_THRESHOLD,
    RANDOM_SEED,
    REPORTS_DIR,
)
from src.train import split_modeling_data


def classify_psi_status(psi_value: float) -> str:
    if psi_value < PSI_AMBER_THRESHOLD:
        return "Stable"
    if psi_value < PSI_RED_THRESHOLD:
        return "Moderate Shift"
    return "Significant Drift"


def compute_psi(expected: np.ndarray, actual: np.ndarray, n_bins: int = 10) -> float:
    """Compute Population Stability Index (PSI) using quantile bins fit on expected."""
    exp = np.asarray(expected, dtype=float)
    act = np.asarray(actual, dtype=float)
    exp = exp[np.isfinite(exp)]
    act = act[np.isfinite(act)]
    if len(exp) == 0 or len(act) == 0:
        return 0.0

    quantiles = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(exp, quantiles))
    if len(edges) < 2:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf

    exp_counts, _ = np.histogram(exp, bins=edges)
    act_counts, _ = np.histogram(act, bins=edges)

    eps = 1e-6
    exp_pct = np.clip(exp_counts / max(len(exp), 1), eps, None)
    act_pct = np.clip(act_counts / max(len(act), 1), eps, None)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def _segment_calibration(
    test_df: pd.DataFrame,
    pred_pp: np.ndarray,
    group_col: str,
) -> list[dict]:
    temp = test_df[[group_col, "exposure", "claim_amount"]].copy()
    temp["pred_loss"] = pred_pp * temp["exposure"].to_numpy(dtype=float)
    grouped = (
        temp.groupby(group_col, as_index=False)
        .agg(
            policy_count=("exposure", "count"),
            exposure=("exposure", "sum"),
            actual_loss=("claim_amount", "sum"),
            predicted_loss=("pred_loss", "sum"),
        )
        .sort_values(group_col)
    )
    rows: list[dict] = []
    for _, r in grouped.iterrows():
        pred_l = float(r["predicted_loss"])
        act_l = float(r["actual_loss"])
        exp = float(r["exposure"])
        ae = act_l / pred_l if pred_l > 0 else 0.0
        flag = "Review" if (abs(ae - 1.0) > 0.20 and exp >= 500.0) else "OK"
        rows.append(
            {
                "segment": str(r[group_col]),
                "policy_count": int(r["policy_count"]),
                "exposure": round(exp, 2),
                "actual_loss": round(act_l, 2),
                "predicted_loss": round(pred_l, 2),
                "ae_ratio": round(ae, 4),
                "calibration_flag": flag,
            }
        )
    return rows


def _run_fraud_triage(
    df: pd.DataFrame,
    sev_model,
    seed: int = RANDOM_SEED,
) -> dict:
    claims_df = df[df["claim_amount"] > 0].copy().reset_index(drop=True)
    if len(claims_df) < 20:
        return {
            "total_claim_policies": len(claims_df),
            "high_priority_count": 0,
            "medium_priority_count": 0,
            "high_priority_amount": 0.0,
            "top_cases": [],
        }

    pred_sev = np.clip(np.asarray(sev_model.predict(claims_df[FEATURE_COLUMNS]), dtype=float), 1.0, None)
    actual_sev = (claims_df["claim_amount"] / claims_df["claim_count"]).to_numpy(dtype=float)
    sev_ratio = actual_sev / pred_sev

    claims_df["pred_severity"] = np.round(pred_sev, 2)
    claims_df["severity_ratio"] = np.round(sev_ratio, 3)

    iso_features = np.column_stack(
        [
            claims_df["claim_count"].to_numpy(dtype=float),
            np.log1p(claims_df["claim_amount"].to_numpy(dtype=float)),
            np.log1p(np.clip(sev_ratio, 0.0, None)),
            claims_df["bonus_malus"].to_numpy(dtype=float),
            claims_df["driv_age"].to_numpy(dtype=float),
            claims_df["veh_power"].to_numpy(dtype=float),
            claims_df["exposure"].to_numpy(dtype=float),
        ]
    )
    iso = IsolationForest(n_estimators=100, contamination=0.02, random_state=seed)
    anomaly_pred = iso.fit_predict(iso_features)
    anomaly_score = -iso.decision_function(iso_features)

    claims_df["anomaly_score"] = np.round(anomaly_score, 4)
    high_mask = (anomaly_pred == -1) & ((sev_ratio >= 3.0) | (claims_df["claim_count"] >= 2))
    med_mask = (~high_mask) & ((anomaly_pred == -1) | (sev_ratio >= 5.0))
    claims_df["triage_tier"] = np.where(
        high_mask,
        "High Priority (SIU)",
        np.where(med_mask, "Medium Priority", "Standard"),
    )

    high_df = claims_df[claims_df["triage_tier"] == "High Priority (SIU)"].sort_values(
        ["severity_ratio", "claim_amount"], ascending=False
    )
    top_cols = [
        "policy_id",
        "region_code",
        "driv_age",
        "bonus_malus",
        "claim_count",
        "claim_amount",
        "pred_severity",
        "severity_ratio",
        "anomaly_score",
        "triage_tier",
    ]
    return {
        "total_claim_policies": len(claims_df),
        "high_priority_count": int(high_mask.sum()),
        "medium_priority_count": int(med_mask.sum()),
        "high_priority_amount": round(float(high_df["claim_amount"].sum()), 2),
        "top_cases": high_df[top_cols].head(15).to_dict(orient="records"),
    }


def _plot_governance_dashboard(results: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    psi_features = list(results["temporal_2023_vs_2024"]["feature_csi"].keys())
    base_vals = [float(results["temporal_2023_vs_2024"]["feature_csi"][f]["psi"]) for f in psi_features]
    stress_vals = [float(results["stress_shift_verification"]["feature_csi"][f]["psi"]) for f in psi_features]

    labels = ["Score (PP)"] + psi_features
    base_vals = [float(results["temporal_2023_vs_2024"]["score_psi"]["psi"])] + base_vals
    stress_vals = [float(results["stress_shift_verification"]["score_psi"]["psi"])] + stress_vals

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.8), facecolor="#f4f6f9")
    fig.suptitle("Model Governance: PSI/CSI Drift Monitoring & Segment Calibration", fontsize=14, fontweight="bold", color="#0f2942", y=0.96)

    # Left: PSI/CSI Temporal vs Stress Shift
    x = np.arange(len(labels))
    w = 0.36
    ax1.set_facecolor("white")
    ax1.bar(x - w / 2, base_vals, w, color="#1f9d8b", label="2023 vs 2024 (Baseline)")
    ax1.bar(x + w / 2, stress_vals, w, color="#c0392b", alpha=0.86, label="Stress Shift Cohort")
    ax1.axhline(PSI_AMBER_THRESHOLD, color="#e08e0b", linestyle="--", linewidth=1.3, label="Amber (0.10)")
    ax1.axhline(PSI_RED_THRESHOLD, color="#c0392b", linestyle=":", linewidth=1.4, label="Red Drift (0.25)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=25, ha="right", fontsize=8.8)
    ax1.set_ylabel("PSI / CSI Value")
    ax1.set_title("Score PSI & Feature CSI", fontsize=11.5, fontweight="bold", color="#0f2942")
    ax1.legend(fontsize=8.3, frameon=True, facecolor="white")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    # Right: Segment A/E Calibration across driv_age_band
    cal_rows = results["segment_calibration"]["driv_age_band"]
    segs = [r["segment"] for r in cal_rows]
    aes = [float(r["ae_ratio"]) for r in cal_rows]
    bar_colors = ["#1f9d8b" if r["calibration_flag"] == "OK" else "#e08e0b" for r in cal_rows]
    ax2.set_facecolor("white")
    bars = ax2.bar(segs, aes, color=bar_colors, alpha=0.9)
    ax2.axhline(1.0, color="#0f2942", linewidth=1.6, label="Perfect A/E (1.00)")
    ax2.axhspan(0.80, 1.20, color="#1f9d8b", alpha=0.10, label="±20% Tolerance Band")
    for b, v in zip(bars, aes, strict=True):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center", fontsize=8.8, fontweight="bold")
    ax2.set_ylabel("Actual / Expected (A/E) Ratio")
    ax2.set_xlabel("Driver Age Band (Test Set)")
    ax2.set_title("Segment Calibration Check (XGBoost Two-Stage)", fontsize=11.5, fontweight="bold", color="#0f2942")
    ax2.legend(fontsize=8.5, frameon=True, facecolor="white")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    fig.tight_layout(rect=[0.01, 0.02, 0.99, 0.91])
    fig.savefig(out_path, dpi=150, facecolor="#f4f6f9")
    plt.close(fig)


def _write_governance_report(report_path: Path, results: dict) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    t = results["temporal_2023_vs_2024"]
    s = results["stress_shift_verification"]
    f = results["fraud_triage"]

    lines = [
        "# v1.1 Model Governance, PSI/CSI Drift & SIU Fraud Triage Raporu",
        "",
        "## 1. Zamansal Drift (2023 vs 2024) ve Stress-Shift Doğrulaması",
        "",
        "| Metrik / Özellik | 2023 vs 2024 PSI/CSI | Durum | Stress Cohort PSI/CSI | Durum |",
        "|---|---:|---|---:|---|",
        f"| **Predicted Pure Premium (Score PSI)** | `{t['score_psi']['psi']:.5f}` | {t['score_psi']['status']} | `{s['score_psi']['psi']:.5f}` | {s['score_psi']['status']} |",
    ]
    for col in NUMERIC_FEATURES:
        tv = t["feature_csi"][col]
        sv = s["feature_csi"][col]
        lines.append(
            f"| `{col}` | `{tv['psi']:.5f}` | {tv['status']} | `{sv['psi']:.5f}` | {sv['status']} |"
        )

    lines.extend([
        "",
        "## 2. Test Seti Segment Kalibrasyonu (A/E Oranı — `driv_age_band`)",
        "",
        "| Segment | Poliçe | Exposure | Gerçek Hasar | Tahmini Hasar | A/E | Bayrak |",
        "|---|---:|---:|---:|---:|---:|---|",
    ])
    for r in results["segment_calibration"]["driv_age_band"]:
        lines.append(
            f"| `{r['segment']}` | {r['policy_count']:,} | {r['exposure']:,.2f} "
            f"| {r['actual_loss']:,.2f} | {r['predicted_loss']:,.2f} | {r['ae_ratio']:.4f} | {r['calibration_flag']} |"
        )

    lines.extend([
        "",
        "## 3. Hasar Anomali / SIU Fraud Triage Özeti (`IsolationForest`, contamination=`2%`)",
        "",
        "| Metrik | Değer |",
        "|---|---:|",
        f"| İncelenen Hasarlı Poliçe | {f['total_claim_policies']:,} |",
        f"| Yüksek Öncelikli (SIU) Vaka | {f['high_priority_count']:,} |",
        f"| Orta Öncelikli Vaka | {f['medium_priority_count']:,} |",
        f"| Yüksek Öncelikli Toplam Hasar Tutarı | €{f['high_priority_amount']:,.2f} |",
        "",
        "### En Yüksek Öncelikli İlk 5 Anomali Kaydı",
        "",
        "| `policy_id` | Bölge | Sürücü Yaşı | Bonus-Malus | Hasar Adedi | Gerçek Tutar | Tahmini Şiddet | Oran |",
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ])
    for c in f["top_cases"][:5]:
        lines.append(
            f"| {c['policy_id']} | `{c['region_code']}` | {c['driv_age']} | {c['bonus_malus']} "
            f"| {c['claim_count']} | €{c['claim_amount']:,.2f} | €{c['pred_severity']:,.2f} | {c['severity_ratio']:.2f}x |"
        )

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_governance_audit(
    df: pd.DataFrame,
    models_dir: Path = MODELS_DIR,
    figures_dir: Path | None = FIGURES_DIR,
    report_path: Path | None = None,
    governance_json_path: Path | None = None,
    seed: int = RANDOM_SEED,
) -> dict:
    """Execute PSI/CSI temporal drift, stress-shift check, segment A/E, and SIU fraud triage."""
    models_dir = Path(models_dir)
    freq_pipe = joblib.load(models_dir / "freq_xgboost.joblib")
    sev_pipe = joblib.load(models_dir / "sev_xgboost.joblib")

    years = pd.to_datetime(df["policy_date"]).dt.year
    base_df = df[years == 2023].reset_index(drop=True)
    curr_df = df[years == 2024].reset_index(drop=True)
    if base_df.empty or curr_df.empty:
        mid = len(df) // 2
        base_df, curr_df = df.iloc[:mid].reset_index(drop=True), df.iloc[mid:].reset_index(drop=True)

    # Synthetic stress cohort to verify drift alarms fire properly
    stress_df = curr_df.copy()
    stress_df["bonus_malus"] = np.clip(np.round(stress_df["bonus_malus"] * 1.25), 50, 230).astype("int64")
    stress_df["driv_age"] = np.clip(stress_df["driv_age"] - 8, 18, 90).astype("int64")

    def _predict_pp(frame: pd.DataFrame) -> np.ndarray:
        f_pred = np.clip(freq_pipe.predict(frame[FEATURE_COLUMNS]), 1e-6, None)
        s_pred = np.clip(sev_pipe.predict(frame[FEATURE_COLUMNS]), 1.0, None)
        return f_pred * s_pred

    base_pp = _predict_pp(base_df)
    curr_pp = _predict_pp(curr_df)
    stress_pp = _predict_pp(stress_df)

    def _build_drift_block(actual_frame: pd.DataFrame, actual_pp: np.ndarray) -> dict:
        s_psi = compute_psi(base_pp, actual_pp)
        feat_csi = {}
        for col in NUMERIC_FEATURES:
            val = compute_psi(base_df[col].to_numpy(dtype=float), actual_frame[col].to_numpy(dtype=float))
            feat_csi[col] = {"psi": round(val, 5), "status": classify_psi_status(val)}
        return {
            "score_psi": {"psi": round(s_psi, 5), "status": classify_psi_status(s_psi)},
            "feature_csi": feat_csi,
        }

    _, test_df = split_modeling_data(df, test_size=0.20, seed=seed)
    test_pp = _predict_pp(test_df)

    results = {
        "temporal_2023_vs_2024": _build_drift_block(curr_df, curr_pp),
        "stress_shift_verification": _build_drift_block(stress_df, stress_pp),
        "segment_calibration": {
            "driv_age_band": _segment_calibration(test_df, test_pp, "driv_age_band"),
            "bonus_malus_band": _segment_calibration(test_df, test_pp, "bonus_malus_band"),
            "area_code": _segment_calibration(test_df, test_pp, "area_code"),
        },
        "fraud_triage": _run_fraud_triage(df, sev_pipe, seed=seed),
    }

    if figures_dir is not None:
        _plot_governance_dashboard(results, Path(figures_dir) / "governance_psi_and_calibration.png")
    if governance_json_path is not None:
        gp = Path(governance_json_path)
        gp.parent.mkdir(parents=True, exist_ok=True)
        gp.write_text(json.dumps(results, indent=2), encoding="utf-8")
    if report_path is not None:
        _write_governance_report(Path(report_path), results)

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PSI/CSI drift, calibration, and fraud triage audit")
    parser.add_argument("--input", type=str, default=str(MODELING_DATASET_PATH))
    parser.add_argument("--models-dir", type=str, default=str(MODELS_DIR))
    parser.add_argument("--figures-dir", type=str, default=str(FIGURES_DIR))
    parser.add_argument("--report", type=str, default=str(REPORTS_DIR / "v1_1_governance_report.md"))
    args = parser.parse_args()

    df = pd.read_parquet(Path(args.input))
    res = run_governance_audit(
        df=df,
        models_dir=Path(args.models_dir),
        figures_dir=Path(args.figures_dir),
        report_path=Path(args.report) if args.report else None,
        governance_json_path=REPORTS_DIR / "governance_metrics.json",
    )
    print(
        f"Governance audit complete: "
        f"2023v24 Score PSI={res['temporal_2023_vs_2024']['score_psi']['psi']:.5f} | "
        f"Stress Score PSI={res['stress_shift_verification']['score_psi']['psi']:.5f} | "
        f"SIU High Priority={res['fraud_triage']['high_priority_count']:,}"
    )


if __name__ == "__main__":
    main()
