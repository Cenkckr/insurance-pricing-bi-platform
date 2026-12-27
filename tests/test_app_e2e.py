"""End-to-end pipeline and Streamlit AppTest smoke tests."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.config import PROJECT_ROOT
from src.pipeline import bootstrap_cloud_demo, run_full_pipeline
from src.scoring import load_pricing_models, score_policy


def test_full_pipeline_synthetic_end_to_end_isolated(tmp_path: Path) -> None:
    db_path = tmp_path / "e2e_dw.sqlite"
    db_url = f"sqlite:///{db_path.as_posix()}"
    modeling_path = tmp_path / "modeling.parquet"
    models_dir = tmp_path / "models"
    figures_dir = tmp_path / "figures"
    screenshots_dir = tmp_path / "screenshots"
    csv_dir = tmp_path / "bi_export"
    reports_dir = tmp_path / "reports"

    result = run_full_pipeline(
        mode="synthetic",
        n_synthetic=1000,
        db_url=db_url,
        modeling_path=modeling_path,
        models_dir=models_dir,
        figures_dir=figures_dir,
        screenshots_dir=screenshots_dir,
        csv_dir=csv_dir,
        reports_dir=reports_dir,
        n_shap=60,
        write_tracked_jsons=False,
        seed=42,
    )

    assert result["audit"]["clean_policy_rows"] == 1000
    assert (reports_dir / "faz1_etl_report.md").exists()
    assert (reports_dir / "faz2_modeling_report.md").exists()
    assert (reports_dir / "faz3_bi_report.md").exists()
    assert (models_dir / "freq_xgboost.joblib").exists()
    assert (models_dir / "sev_xgboost.joblib").exists()
    assert (models_dir / "model_metrics.json").exists()
    assert len(list(figures_dir.glob("*.png"))) == 8
    assert len(list(screenshots_dir.glob("*.png"))) == 3
    assert len(list(csv_dir.glob("*.csv"))) == 7

    # Verify live single-policy scoring & local SHAP on isolated models
    models = load_pricing_models(models_dir)
    scored = score_policy(
        policy_input={
            "veh_power": 8,
            "veh_age": 4,
            "driv_age": 23,
            "bonus_malus": 105,
            "density": 2500.0,
            "area_code": "E",
            "veh_brand": "B2",
            "veh_gas": "Diesel",
            "region_code": "R82",
        },
        models=models,
        exposure=1.0,
        expense_loading=0.25,
        portfolio_avg_pure_premium=float(result["portfolio_kpi"]["pure_premium"]),
    )
    assert scored["xgboost"]["frequency"] > 0
    assert scored["xgboost"]["severity"] > 0
    assert scored["xgboost"]["technical_quote"] > scored["xgboost"]["pure_premium"]
    assert scored["risk_tier"] in {"Low Risk", "Moderate Risk", "Elevated Risk", "High Risk"}
    assert scored["local_shap_df"]["abs_shap"].is_monotonic_decreasing


def test_bootstrap_cloud_demo_isolated(tmp_path: Path) -> None:
    demo_dir = tmp_path / "cloud_demo"
    res = bootstrap_cloud_demo(base_dir=demo_dir, n_synthetic=400, seed=42)
    assert Path(res["modeling_path"]).exists()
    assert (demo_dir / "demo_dw.sqlite").exists()
    assert (Path(res["models_dir"]) / "freq_xgboost.joblib").exists()
    assert (Path(res["models_dir"]) / "sev_xgboost.joblib").exists()


def test_streamlit_app_smoke_renders_without_exception() -> None:
    app_path = PROJECT_ROOT / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    assert len(at.exception) == 0, f"Streamlit exceptions: {at.exception}"
    assert len(at.title) >= 1
    assert "Insurance Pricing" in at.title[0].value
