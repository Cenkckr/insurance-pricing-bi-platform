"""Interactive 5-tab Streamlit platform: Pricing, BI KPIs, What-If Simulator, Governance & SHAP."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.bi_export import load_dw_views_and_tables
from src.config import (
    BI_SCREENSHOTS_DIR,
    DEFAULT_PRICE_ELASTICITY,
    FIGURES_DIR,
    MODELING_DATASET_PATH,
    MODELS_DIR,
    REGION_NAME_MAP,
    REPORTS_DIR,
    get_database_url,
)
from src.pipeline import bootstrap_cloud_demo
from src.scoring import load_pricing_models, score_policy
from src.simulator import simulate_tariff_scenario

st.set_page_config(
    page_title="Insurance Pricing & BI Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def _cached_models(models_dir_str: str) -> dict:
    return load_pricing_models(Path(models_dir_str))


@st.cache_data(ttl=300)
def _cached_dw_views(db_url: str) -> dict[str, pd.DataFrame]:
    views, _ = load_dw_views_and_tables(db_url, export_tables=False)
    return views


@st.cache_data(ttl=300)
def _cached_simulator_df(dataset_path_str: str) -> pd.DataFrame:
    df = pd.read_parquet(Path(dataset_path_str))
    if len(df) > 100_000:
        return df.sample(n=100_000, random_state=42).reset_index(drop=True)
    return df


@st.cache_resource
def _cached_cloud_demo() -> dict[str, Path | str]:
    return bootstrap_cloud_demo()


def _artifacts_ready() -> tuple[bool, bool]:
    models_ok = all(
        (MODELS_DIR / name).exists()
        for name in ["freq_xgboost.joblib", "sev_xgboost.joblib", "freq_glm.joblib", "sev_glm.joblib"]
    )
    db_url = get_database_url()
    dw_ok = Path(db_url.removeprefix("sqlite:///")).exists() if db_url.startswith("sqlite:///") else True
    return models_ok, dw_ok


def main() -> None:
    st.title("🛡️ End-to-End Insurance Pricing, Claim DW & Executive BI Platform")
    st.caption(
        "freMTPL2 OpenML  |  PostgreSQL / SQLite Star Schema  |  GLM / RF / XGBoost / Tweedie  |  SHAP XAI  |  PSI Governance"
    )
    st.info(
        "**Aktüeryal Şeffaflık Notu:** Ham `freMTPL2` veri setinde sigortacı tarife primi ve poliçe takvim tarihi yer almaz. "
        "`estimated_premium` ve `policy_date` (2023–2024) KPI/trend/simülasyon görünümleri için deterministik türetilmiş zenginleştirmelerdir."
    )

    models_ok, dw_ok = _artifacts_ready()
    if models_ok and dw_ok:
        active_models_dir = MODELS_DIR
        active_db_url = get_database_url()
        active_modeling_path = MODELING_DATASET_PATH
        demo_mode = False
    else:
        with st.spinner("İlk açılış demo ortamı hazırlanıyor (sentetik 1,200 poliçe)..."):
            demo = _cached_cloud_demo()
        active_models_dir = Path(demo["models_dir"])
        active_db_url = str(demo["db_url"])
        active_modeling_path = Path(demo["modeling_path"])
        demo_mode = True
        st.info(
            "**Streamlit Cloud Demo Modu:** Canlı poliçe skorlama, SQL KPI ve What-If simülatörü otomatik üretilmiş "
            "1,200 poliçelik sentetik demo üzerinde çalışmaktadır. *Model Doğrulama*, *Governance* ve *BI Görselleri* "
            "ise tam `678,013` poliçelik gerçek `freMTPL2` çalıştırmasının doğrulanmış sonuçlarıdır."
        )

    # Sidebar Underwriting Profile Inputs
    st.sidebar.header("📋 Poliçe Risk Profili")
    driv_age = st.sidebar.slider("Sürücü Yaşı (driv_age)", min_value=18, max_value=90, value=32)
    bonus_malus = st.sidebar.slider("Bonus-Malus Katsayısı", min_value=50, max_value=230, value=90)
    veh_power = st.sidebar.slider("Araç Gücü Sınıfı (veh_power)", min_value=4, max_value=15, value=7)
    veh_age = st.sidebar.slider("Araç Yaşı (veh_age)", min_value=0, max_value=30, value=5)
    density = st.sidebar.number_input("Nüfus Yoğunluğu (density)", min_value=1.0, max_value=30000.0, value=1200.0, step=100.0)
    area_code = st.sidebar.selectbox("Bölge Yoğunluk Sınıfı (area_code)", ["A", "B", "C", "D", "E", "F"], index=3)
    veh_brand = st.sidebar.selectbox(
        "Araç Markası (veh_brand)",
        ["B1", "B2", "B3", "B4", "B5", "B6", "B10", "B11", "B12", "B13", "B14"],
        index=1,
    )
    veh_gas = st.sidebar.selectbox("Yakıt Tipi (veh_gas)", ["Regular", "Diesel"], index=0)
    region_code = st.sidebar.selectbox(
        "Bölge (region_code)",
        sorted(REGION_NAME_MAP.keys()),
        index=sorted(REGION_NAME_MAP.keys()).index("R82"),
        format_func=lambda c: f"{c} — {REGION_NAME_MAP[c]}",
    )
    exposure = st.sidebar.slider("Poliçe Süresi / Maruziyet (exposure)", min_value=0.1, max_value=1.0, value=1.0, step=0.05)
    expense_loading = st.sidebar.slider("Gider & Kâr Yükü (loading)", min_value=0.0, max_value=0.50, value=0.25, step=0.05)

    policy_input = {
        "veh_power": veh_power,
        "veh_age": veh_age,
        "driv_age": driv_age,
        "bonus_malus": bonus_malus,
        "density": density,
        "area_code": area_code,
        "veh_brand": veh_brand,
        "veh_gas": veh_gas,
        "region_code": region_code,
    }

    views = _cached_dw_views(active_db_url)
    port_row = views["vw_portfolio_kpi_summary"].iloc[0]
    portfolio_avg_pp = float(port_row["pure_premium"])

    tab_score, tab_bi, tab_sim, tab_gov, tab_model = st.tabs(
        [
            "🎯 Poliçe Risk & Lokal SHAP",
            "📊 Yönetici BI & SQL KPI'ları",
            "🧮 What-If Tarife Simülatörü",
            "🛡️ Governance, PSI & Fraud Triage",
            "🧠 Model Doğrulama, Tweedie & SHAP",
        ]
    )

    # ------------------------------------------------------------------
    # TAB 1: Live Policy Scoring & Local SHAP
    # ------------------------------------------------------------------
    with tab_score:
        models = _cached_models(str(active_models_dir))
        scored = score_policy(
            policy_input=policy_input,
            models=models,
            exposure=exposure,
            expense_loading=expense_loading,
            portfolio_avg_pure_premium=portfolio_avg_pp,
        )
        xgb_res = scored["xgboost"]
        glm_res = scored["glm"]
        tw_res = scored.get("xgboost_tweedie")

        st.subheader("XGBoost Fiyatlandırma & Risk Özeti")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Risk Sınıfı", scored["risk_tier"], f"{scored['risk_index_vs_portfolio']:.2f}x portföy")
        c2.metric("Yıllık Frekans", f"{xgb_res['frequency'] * 100:.2f}%", f"GLM: {glm_res['frequency'] * 100:.2f}%")
        c3.metric("Hasar Olasılığı", f"{xgb_res['claim_probability'] * 100:.2f}%", f"Exp={exposure:.2f}")
        c4.metric("Beklenen Şiddet", f"€{xgb_res['severity']:,.0f}", f"GLM: €{glm_res['severity']:,.0f}")
        c5.metric(
            "Teknik Prim Teklifi",
            f"€{xgb_res['technical_quote']:,.2f}",
            f"Tweedie: €{tw_res['technical_quote']:,.2f}" if tw_res else f"Saf Prim: €{xgb_res['pure_premium']:,.2f}",
        )

        st.divider()
        col_left, col_right = st.columns([1.35, 1.0])
        with col_left:
            st.markdown("#### Lokal SHAP Risk Sürücüleri (Top 10 — XGBoost Frekans, Log-Margin)")
            top_local = scored["local_shap_df"].head(10).sort_values("shap_value", ascending=True)
            colors = ["#c0392b" if v > 0 else "#1f9d8b" for v in top_local["shap_value"]]
            fig_shap = go.Figure(
                go.Bar(
                    x=top_local["shap_value"],
                    y=top_local["feature"],
                    orientation="h",
                    marker_color=colors,
                    text=[f"{v:+.4f}" for v in top_local["shap_value"]],
                    textposition="outside",
                )
            )
            fig_shap.update_layout(
                xaxis_title="SHAP Katkısı (Log-Margin — Kırmızı: Risk Artışı, Yeşil: Risk Azalışı)",
                height=380,
                margin={"l": 20, "r": 40, "t": 20, "b": 40},
            )
            st.plotly_chart(fig_shap, use_container_width=True)

        with col_right:
            st.markdown("#### XGBoost (Two-Stage vs Tweedie) & GLM")
            rows = [
                {
                    "Metrik": "Yıllık Saf Prim (€)",
                    "XGBoost 2-Aşamalı": round(xgb_res["pure_premium"], 2),
                    "XGBoost Tweedie": round(tw_res["pure_premium"], 2) if tw_res else None,
                    "GLM Baseline": round(glm_res["pure_premium"], 2),
                },
                {
                    "Metrik": "Beklenen Hasar (€)",
                    "XGBoost 2-Aşamalı": round(xgb_res["expected_loss"], 2),
                    "XGBoost Tweedie": round(tw_res["expected_loss"], 2) if tw_res else None,
                    "GLM Baseline": round(glm_res["expected_loss"], 2),
                },
                {
                    "Metrik": "Ticari Teknik Teklif (€)",
                    "XGBoost 2-Aşamalı": round(xgb_res["technical_quote"], 2),
                    "XGBoost Tweedie": round(tw_res["technical_quote"], 2) if tw_res else None,
                    "GLM Baseline": round(glm_res["technical_quote"], 2),
                },
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            with st.expander("Tüm Lokal SHAP Değerlerini Göster"):
                st.dataframe(scored["local_shap_df"], use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # TAB 2: Executive BI & SQL DW KPIs
    # ------------------------------------------------------------------
    with tab_bi:
        st.subheader("Portföy Genel KPI Özeti (`vw_portfolio_kpi_summary`)")
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Poliçe Sayısı", f"{int(port_row['policy_count']):,}")
        k2.metric("Toplam Exposure", f"{float(port_row['total_exposure']):,.0f}")
        k3.metric("Hasar Frekansı", f"{float(port_row['claim_frequency']) * 100:.2f}%")
        k4.metric("Hasar Şiddeti", f"€{float(port_row['claim_severity']):,.2f}")
        k5.metric("Loss Ratio", f"{float(port_row['loss_ratio']) * 100:.2f}%")

        reg_df = views["vw_region_kpi"].copy()
        trend_df = views["vw_monthly_kpi_trend"].copy()

        selected_regions = st.multiselect(
            "Bölge Filtresi (`vw_region_kpi`)",
            options=reg_df["region_code"].tolist(),
            default=reg_df["region_code"].head(12).tolist(),
        )
        filtered_reg = reg_df[reg_df["region_code"].isin(selected_regions)] if selected_regions else reg_df

        b1, b2 = st.columns(2)
        with b1:
            fig_reg = px.bar(
                filtered_reg.sort_values("loss_ratio", ascending=True),
                x="loss_ratio",
                y="region_name",
                orientation="h",
                color="loss_ratio",
                color_continuous_scale="RdYlGn_r",
                title="Bölgesel Loss Ratio Sıralaması",
                labels={"loss_ratio": "Loss Ratio", "region_name": "Bölge"},
            )
            fig_reg.add_vline(x=0.85, line_dash="dash", line_color="#1f9d8b", annotation_text="Hedef 0.85")
            fig_reg.update_layout(height=420, margin={"l": 10, "r": 10, "t": 40, "b": 20})
            st.plotly_chart(fig_reg, use_container_width=True)

        with b2:
            fig_tr = px.line(
                trend_df,
                x="year_month",
                y="rolling_3m_loss_ratio",
                markers=True,
                title="Aylık 3A Hareketli Ortalama Loss Ratio (`vw_monthly_kpi_trend`)",
                labels={"year_month": "Yıl-Ay", "rolling_3m_loss_ratio": "3A Ort. Loss Ratio"},
            )
            fig_tr.add_hline(y=0.85, line_dash="dash", line_color="#1f9d8b", annotation_text="Hedef 0.85")
            fig_tr.update_layout(height=420, margin={"l": 10, "r": 10, "t": 40, "b": 20})
            st.plotly_chart(fig_tr, use_container_width=True)

        if demo_mode:
            st.caption("Kaynak: Otomatik üretilmiş sentetik demo SQLite veri ambarı (1,200 poliçe).")
        st.markdown("#### Power BI Stilinde Yönetici Dashboard Görselleri (`bi/screenshots/`)")
        for shot_name, caption in [
            ("01_executive_kpi_overview.png", "Yönetici KPI Özeti & Aylık Trend"),
            ("02_regional_loss_ratio_map.png", "Bölgesel Loss Ratio & Frekans vs Şiddet"),
            ("03_risk_segment_heatmap.png", "Risk Segmentasyon Isı Haritası (Yaş × Bonus-Malus)"),
        ]:
            shot_path = BI_SCREENSHOTS_DIR / shot_name
            if shot_path.exists():
                st.image(str(shot_path), caption=caption, use_container_width=True)

    # ------------------------------------------------------------------
    # TAB 3: What-If Tariff Simulator
    # ------------------------------------------------------------------
    with tab_sim:
        st.subheader("🧮 What-If Tarife & Elastikiyet Simülatörü")
        if active_modeling_path.exists():
            sim_df = _cached_simulator_df(str(active_modeling_path))
            s1, s2, s3, s4, s5 = st.columns(5)
            d10_chg = s1.slider("D10 Risk Dilimi Artışı (%)", -10, 50, 20) / 100.0
            d9_chg = s2.slider("D9 Risk Dilimi Artışı (%)", -10, 40, 10) / 100.0
            young_chg = s3.slider("Genç Sürücü (<25) Ek (%)", 0, 40, 15) / 100.0
            malus_chg = s4.slider("Malus (>=100) Ek (%)", 0, 40, 10) / 100.0
            elasticity = s5.slider("Fiyat Elastikiyeti", -1.0, 0.0, DEFAULT_PRICE_ELASTICITY, 0.05)

            sim_res = simulate_tariff_scenario(
                sim_df,
                d10_rate_change=d10_chg,
                d9_rate_change=d9_chg,
                young_driver_surcharge=young_chg,
                malus_surcharge=malus_chg,
                price_elasticity=elasticity,
            )
            base_s, new_s = sim_res["baseline"], sim_res["scenario"]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Mevcut Loss Ratio", f"{base_s['loss_ratio'] * 100:.2f}%", "Hedef: 85.0%")
            m2.metric("Simüle Loss Ratio", f"{new_s['loss_ratio'] * 100:.2f}%", f"{new_s['loss_ratio_delta_pp']:+.2f} pp")
            m3.metric("Kalan Portföy (Retention)", f"{new_s['retention_rate'] * 100:.2f}%", f"{new_s['exposure']:,.0f} exp.")
            m4.metric("Teknik Kâr / Marj", f"€{new_s['underwriting_margin']:,.0f}", f"Baz: €{base_s['underwriting_margin']:,.0f}")

            d_comp = sim_res["decile_comparison"]
            fig_sim = go.Figure()
            fig_sim.add_bar(x=d_comp["decile"], y=d_comp["base_loss_ratio_pct"], name="Baz Loss Ratio (%)")
            fig_sim.add_bar(x=d_comp["decile"], y=d_comp["new_loss_ratio_pct"], name="Simüle Loss Ratio (%)")
            fig_sim.add_hline(y=85.0, line_dash="dash", line_color="#1f9d8b", annotation_text="Hedef 85%")
            fig_sim.update_layout(
                barmode="group",
                title="Risk Dilimi Bazında Loss Ratio Değişimi",
                xaxis_title="Risk Dilimi (Decile)",
                yaxis_title="Loss Ratio (%)",
                height=380,
            )
            st.plotly_chart(fig_sim, use_container_width=True)
        else:
            st.info("Simülatör için `data/processed/modeling_dataset.parquet` gerekli.")

    # ------------------------------------------------------------------
    # TAB 4: Governance, PSI/CSI Drift & SIU Fraud Triage
    # ------------------------------------------------------------------
    with tab_gov:
        gov_path = REPORTS_DIR / "governance_metrics.json"
        if gov_path.exists():
            gov = json.loads(gov_path.read_text(encoding="utf-8"))
            t_score = gov["temporal_2023_vs_2024"]["score_psi"]
            s_score = gov["stress_shift_verification"]["score_psi"]
            ft = gov["fraud_triage"]

            g1, g2, g3, g4 = st.columns(4)
            g1.metric("2023→2024 Score PSI", f"{t_score['psi']:.5f}", t_score["status"])
            g2.metric("Stress-Shift Score PSI", f"{s_score['psi']:.5f}", s_score["status"])
            g3.metric("SIU Yüksek Öncelikli Vaka", f"{ft['high_priority_count']:,}", f"Orta: {ft['medium_priority_count']:,}")
            g4.metric("SIU Kuyruğu Toplam Tutar", f"€{ft['high_priority_amount']:,.2f}")

            gov_img = FIGURES_DIR / "governance_psi_and_calibration.png"
            if gov_img.exists():
                st.image(str(gov_img), caption="PSI/CSI Drift & Segment A/E Kalibrasyonu", use_container_width=True)

            st.subheader("SIU Hasar Anomali İnceleme Kuyruğu (İlk 15 Yüksek Öncelikli Vaka)")
            if ft["top_cases"]:
                st.dataframe(pd.DataFrame(ft["top_cases"]), use_container_width=True, hide_index=True)

            st.subheader("Segment A/E Kalibrasyon Tablosu (`driv_age_band`)")
            st.dataframe(pd.DataFrame(gov["segment_calibration"]["driv_age_band"]), use_container_width=True, hide_index=True)
        else:
            st.info("`reports/governance_metrics.json` bulunamadı (`python -m src.monitoring` çalıştırın).")

    # ------------------------------------------------------------------
    # TAB 5: Model Validation, Tweedie, Double-Lift & SHAP
    # ------------------------------------------------------------------
    with tab_model:
        metrics_path = REPORTS_DIR / "model_metrics.json"
        if metrics_path.exists():
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
            st.subheader("Bileşik Saf Prim & Tweedie Karşılaştırması (Test Seti)")
            st.dataframe(
                pd.DataFrame(metrics["combined_pure_premium"]).T.reset_index(names="model"),
                use_container_width=True,
                hide_index=True,
            )

            st.subheader("Frekans Modelleri (Test Seti)")
            st.dataframe(pd.DataFrame(metrics["frequency_models"]).T.reset_index(names="model"), use_container_width=True, hide_index=True)

            st.subheader("Şiddet Modelleri (Test Seti)")
            st.dataframe(pd.DataFrame(metrics["severity_models"]).T.reset_index(names="model"), use_container_width=True, hide_index=True)

            if metrics.get("cv_stability"):
                st.subheader("5-Fold Çapraz Doğrulama Kararlılığı (Eğitim Seti İçi)")
                st.dataframe(
                    pd.DataFrame(metrics["cv_stability"]).T.reset_index(names="model"),
                    use_container_width=True,
                    hide_index=True,
                )

            lift_df = pd.DataFrame(metrics["decile_lift_xgboost"])
            fig_lift = go.Figure()
            fig_lift.add_bar(x=lift_df["decile"], y=lift_df["actual_pure_premium"], name="Gerçek Saf Prim")
            fig_lift.add_bar(x=lift_df["decile"], y=lift_df["pred_pure_premium"], name="XGBoost Tahmini")
            fig_lift.update_layout(
                barmode="group",
                title="XGBoost Bileşik Saf Prim — Decile Lift (Test Seti)",
                xaxis_title="Risk Dilimi (Decile)",
                yaxis_title="Saf Prim (€)",
                height=360,
            )
            st.plotly_chart(fig_lift, use_container_width=True)
        else:
            st.info("`reports/model_metrics.json` bulunamadı.")

        st.markdown("#### Double-Lift, Lorenz/Gini & Global SHAP Görselleri (`reports/figures/`)")
        col_a, col_b = st.columns(2)
        for col_obj, fname, cap in [
            (col_a, "double_lift_glm_vs_xgb.png", "Double-Lift: XGBoost vs GLM Baseline"),
            (col_b, "lorenz_gini_curves.png", "Lorenz Eğrileri & Normalize Gini"),
            (col_a, "shap_freq_summary_bar.png", "Frekans XGBoost Global Özellik Önemi"),
            (col_b, "shap_sev_summary_bar.png", "Şiddet XGBoost Global Özellik Önemi"),
            (col_a, "shap_freq_beeswarm.png", "Frekans XGBoost SHAP Beeswarm"),
            (col_b, "shap_local_high_risk_waterfall.png", "Yüksek Riskli Örnek Poliçe Lokal Waterfall"),
        ]:
            fpath = FIGURES_DIR / fname
            if fpath.exists():
                col_obj.image(str(fpath), caption=cap, use_container_width=True)


if __name__ == "__main__":
    main()
