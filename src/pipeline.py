"""Single-command end-to-end orchestrator: ETL -> Training -> SHAP XAI -> BI Export."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.bi_export import generate_bi_assets
from src.config import (
    BI_EXPORT_DIR,
    BI_SCREENSHOTS_DIR,
    DATA_PROCESSED_DIR,
    FIGURES_DIR,
    MODELING_DATASET_PATH,
    MODELS_DIR,
    RANDOM_SEED,
    REPORTS_DIR,
    SYNTHETIC_DEFAULT_N,
    get_database_url,
)
from src.etl import run_etl
from src.explain import generate_xai_artifacts
from src.monitoring import run_governance_audit
from src.train import train_all_models


def run_full_pipeline(
    mode: str = "real",
    n_synthetic: int = SYNTHETIC_DEFAULT_N,
    db_url: str | None = None,
    modeling_path: Path = MODELING_DATASET_PATH,
    models_dir: Path = MODELS_DIR,
    figures_dir: Path = FIGURES_DIR,
    screenshots_dir: Path = BI_SCREENSHOTS_DIR,
    csv_dir: Path = BI_EXPORT_DIR,
    reports_dir: Path = REPORTS_DIR,
    n_shap: int = 2000,
    n_cv_splits: int = 5,
    write_tracked_jsons: bool = True,
    seed: int = RANDOM_SEED,
) -> dict:
    """Execute Faz 1 (ETL & DW), Faz 2 (ML & SHAP XAI), and Faz 3 (BI CSV & PNGs)."""
    resolved_db_url = db_url or get_database_url()
    reports_dir = Path(reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    modeling_path = Path(modeling_path)

    # Faz 1: ETL & Star Schema DW
    audit, kpis = run_etl(
        mode=mode,
        db_url=resolved_db_url,
        n_synthetic=n_synthetic,
        report_path=reports_dir / "faz1_etl_report.md",
        modeling_output_path=modeling_path,
    )

    # Faz 2: Leakage-Free Modeling & SHAP XAI
    df = pd.read_parquet(modeling_path)
    model_results = train_all_models(
        df=df,
        models_dir=Path(models_dir),
        report_path=reports_dir / "faz2_modeling_report.md",
        metrics_output_path=(reports_dir / "model_metrics.json") if write_tracked_jsons else None,
        n_cv_splits=n_cv_splits,
        seed=seed,
    )
    shap_summary = generate_xai_artifacts(
        df=df,
        models_dir=Path(models_dir),
        figures_dir=Path(figures_dir),
        report_path=reports_dir / "faz2_modeling_report.md",
        shap_summary_path=(reports_dir / "shap_top_features.json") if write_tracked_jsons else None,
        n_shap=n_shap,
        seed=seed,
    )

    # Governance: PSI/CSI drift, stress-shift, segment calibration & SIU fraud triage
    governance_summary = run_governance_audit(
        df=df,
        models_dir=Path(models_dir),
        figures_dir=Path(figures_dir),
        report_path=reports_dir / "v1_1_governance_report.md",
        governance_json_path=(reports_dir / "governance_metrics.json") if write_tracked_jsons else None,
        seed=seed,
    )

    # Faz 3: Power BI CSV Export & Executive Dashboard Screenshots
    bi_counts = generate_bi_assets(
        db_url=resolved_db_url,
        screenshots_dir=Path(screenshots_dir),
        csv_dir=Path(csv_dir),
        report_path=reports_dir / "faz3_bi_report.md",
    )

    return {
        "audit": audit,
        "portfolio_kpi": kpis["vw_portfolio_kpi_summary"].iloc[0].to_dict(),
        "model_results": model_results,
        "shap_summary": shap_summary,
        "governance_summary": governance_summary,
        "bi_csv_counts": bi_counts,
    }


def bootstrap_cloud_demo(
    base_dir: Path = DATA_PROCESSED_DIR / "cloud_demo",
    n_synthetic: int = 1200,
    seed: int = RANDOM_SEED,
) -> dict[str, Path | str]:
    """Create lightweight isolated synthetic DW & models for zero-click Streamlit Cloud boot."""
    base_dir = Path(base_dir)
    db_path = base_dir / "demo_dw.sqlite"
    db_url = f"sqlite:///{db_path.as_posix()}"
    modeling_path = base_dir / "modeling.parquet"
    models_dir = base_dir / "models"

    if (
        db_path.exists()
        and modeling_path.exists()
        and (models_dir / "freq_xgboost.joblib").exists()
        and (models_dir / "sev_xgboost.joblib").exists()
    ):
        return {
            "db_url": db_url,
            "models_dir": models_dir,
            "modeling_path": modeling_path,
        }

    base_dir.mkdir(parents=True, exist_ok=True)
    run_etl(
        mode="synthetic",
        db_url=db_url,
        n_synthetic=n_synthetic,
        report_path=None,
        modeling_output_path=modeling_path,
    )
    df = pd.read_parquet(modeling_path)
    train_all_models(
        df=df,
        models_dir=models_dir,
        report_path=None,
        metrics_output_path=None,
        n_cv_splits=0,
        seed=seed,
    )
    return {
        "db_url": db_url,
        "models_dir": models_dir,
        "modeling_path": modeling_path,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full end-to-end insurance pricing & BI pipeline")
    parser.add_argument("--mode", choices=["real", "synthetic"], default="real")
    parser.add_argument("--n-synthetic", type=int, default=SYNTHETIC_DEFAULT_N)
    parser.add_argument("--db-url", type=str, default=None)
    parser.add_argument("--n-shap", type=int, default=2000)
    args = parser.parse_args()

    result = run_full_pipeline(
        mode=args.mode,
        n_synthetic=args.n_synthetic,
        db_url=args.db_url,
        n_shap=args.n_shap,
    )
    port = result["portfolio_kpi"]
    xgb_freq = result["model_results"]["frequency_models"]["xgboost_poisson"]
    print(
        f"Full pipeline complete ({args.mode}): {int(port['policy_count']):,} policies | "
        f"Loss Ratio={float(port['loss_ratio']):.4f} | "
        f"XGBoost ROC-AUC={xgb_freq['roc_auc']:.5f} | "
        f"BI CSVs={len(result['bi_csv_counts'])}"
    )


if __name__ == "__main__":
    main()
