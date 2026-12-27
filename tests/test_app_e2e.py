"""End-to-end pipeline and Streamlit AppTest smoke tests."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from app.theme import (
    DARK_THEME,
    LIGHT_THEME,
    build_theme_css,
    render_data_table_html,
    render_header_html,
    render_kpi_grid_html,
    render_quote_cards_html,
    render_sidebar_brand_html,
    render_topbar_brand_html,
)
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


def test_theme_css_and_html_builders() -> None:
    sample_cards = [
        {"label": "Policies", "value": "678,013", "delta": "Active", "accent": "#0077B6", "tone": "info"},
        {"label": "Loss Ratio", "value": "94.19%", "delta": "+9.2 pp", "accent": "#DC2626", "tone": "neg"},
    ]
    sample_scored = {
        "glm": {"frequency": 0.08, "claim_probability": 0.077, "severity": 1500.0, "pure_premium": 120.0, "expected_loss": 120.0, "technical_quote": 160.0},
        "xgboost": {"frequency": 0.11, "claim_probability": 0.104, "severity": 1400.0, "pure_premium": 154.0, "expected_loss": 154.0, "technical_quote": 205.33},
        "xgboost_tweedie": {"pure_premium": 148.0, "expected_loss": 148.0, "technical_quote": 197.33},
        "risk_tier": "Moderate Risk",
        "risk_index_vs_portfolio": 1.02,
    }
    for theme, is_dark in [(LIGHT_THEME, False), (DARK_THEME, True)]:
        css = build_theme_css(theme)
        assert theme["canvas"] in css
        assert theme["card"] in css
        assert theme["primary"] in css
        assert "Fraunces" in css and "DM Sans" in css and "IBM Plex Mono" in css

        brand = render_sidebar_brand_html(theme, "EN")
        assert "Aurelia Assurance" in brand
        topbar = render_topbar_brand_html(theme, "TR")
        assert "AURELIA ASSURANCE" in topbar

        header_en = render_header_html(theme, is_dark, False, "678,013", "EN")
        assert "Aurelia Assurance" in header_en and "Motor Pricing &amp; Risk Intelligence" in header_en
        header_tr = render_header_html(theme, is_dark, False, "678,013", "TR")
        assert "Motor Fiyatlama &amp; Risk İstihbaratı" in header_tr

        kpis = render_kpi_grid_html(sample_cards, theme)
        assert "678,013" in kpis and "94.19%" in kpis
        quotes_en = render_quote_cards_html(sample_scored, 1.0, 0.25, theme, "EN")
        assert "GLM Two-Stage" in quotes_en and "XGBoost Two-Stage" in quotes_en and "XGBoost Tweedie" in quotes_en
        quotes_tr = render_quote_cards_html(sample_scored, 1.0, 0.25, theme, "TR")
        assert "Aurelia Önerisi" in quotes_tr and "Orta Risk" in quotes_tr

        tbl_en = render_data_table_html(["Model", "Status"], [["XGBoost", "Stable"]], theme, right_align_cols=set(), lang="EN")
        assert "XGBoost" in tbl_en and "Stable" in tbl_en
        tbl_tr = render_data_table_html(["Model", "Durum"], [["XGBoost", "Stable"]], theme, right_align_cols=set(), lang="TR")
        assert "XGBoost" in tbl_tr and "Stabil" in tbl_tr


def test_streamlit_app_smoke_renders_without_exception() -> None:
    app_path = PROJECT_ROOT / "app" / "streamlit_app.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    assert len(at.exception) == 0, f"Streamlit Light Mode (EN) exceptions: {at.exception}"

    # Verify Dark Mode toggle runs cleanly without exceptions
    if at.toggle:
        at.toggle[0].set_value(True).run()
        assert len(at.exception) == 0, f"Streamlit Dark Mode exceptions: {at.exception}"

    # Verify EN -> TR language switcher runs cleanly without exceptions
    if hasattr(at, "segmented_control") and at.segmented_control:
        at.segmented_control[0].set_value("TR").run()
        assert len(at.exception) == 0, f"Streamlit TR Mode exceptions: {at.exception}"
