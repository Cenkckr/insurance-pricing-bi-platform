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

from app.theme import (
    build_theme_css,
    get_theme,
    render_comparison_table_html,
    render_hero_html,
    render_kpi_grid_html,
    render_quote_cards_html,
    style_plotly_fig,
)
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

PROFILE_PRESETS = {
    "safe": {
        "driv_age": 48,
        "bonus_malus": 50,
        "veh_power": 5,
        "veh_age": 8,
        "density": 180.0,
        "area_code": "A",
        "veh_brand": "B1",
        "veh_gas": "Regular",
        "region_code": "R53",
    },
    "standard": {
        "driv_age": 34,
        "bonus_malus": 75,
        "veh_power": 7,
        "veh_age": 5,
        "density": 1200.0,
        "area_code": "D",
        "veh_brand": "B2",
        "veh_gas": "Regular",
        "region_code": "R82",
    },
    "high_risk": {
        "driv_age": 21,
        "bonus_malus": 125,
        "veh_power": 11,
        "veh_age": 2,
        "density": 8500.0,
        "area_code": "E",
        "veh_brand": "B12",
        "veh_gas": "Diesel",
        "region_code": "R93",
    },
}


def _apply_preset(preset_key: str) -> None:
    for k, v in PROFILE_PRESETS[preset_key].items():
        st.session_state[k] = v


def _init_profile_state() -> None:
    for k, v in PROFILE_PRESETS["standard"].items():
        if k not in st.session_state:
            st.session_state[k] = v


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
    _init_profile_state()

    # Sidebar Branding + Theme Switcher
    st.sidebar.markdown(
        '<div class="ins-sidebar-brand">'
        '<div class="ins-sidebar-brand-title">🛡️ Actuarial Pricing Studio</div>'
        '<div class="ins-sidebar-brand-sub">freMTPL2 · ML Pricing &amp; BI Suite</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    dark_mode = st.sidebar.toggle("🌙 Karanlık Mod", value=False, key="dark_mode")
    theme = get_theme(dark_mode)
    st.markdown(build_theme_css(theme), unsafe_allow_html=True)

    # Resolve active runtime artifacts (full local freMTPL2 vs zero-click cloud demo)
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

    views = _cached_dw_views(active_db_url)
    port_row = views["vw_portfolio_kpi_summary"].iloc[0]
    portfolio_avg_pp = float(port_row["pure_premium"])
    policy_count_label = f"{int(port_row['policy_count']):,}"

    # Hero Banner (Akur8-inspired)
    st.markdown(render_hero_html(theme, dark_mode, demo_mode, policy_count_label), unsafe_allow_html=True)

    if demo_mode:
        st.info(
            "**Canlı Demo Modu:** Anlık poliçe skorlama, SQL KPI ve What-If simülatörü otomatik üretilmiş `1,200` poliçelik "
            "sentetik veri üzerinde çalışmaktadır. *Model Doğrulama*, *Governance* ve *BI Görselleri* ise tam `678,013` poliçelik "
            "gerçek `freMTPL2` çalıştırmasının doğrulanmış sonuçlarıdır."
        )
    else:
        st.info(
            "**Aktüeryal Şeffaflık Notu:** Ham `freMTPL2` veri setinde sigortacı tarife primi ve poliçe takvim tarihi yer almaz; "
            "`estimated_premium` ve `policy_date` (2023–2024) deterministik türetilmiş zenginleştirmelerdir."
        )

    # Sidebar Quick Risk Presets + Underwriting Inputs
    st.sidebar.markdown("#### ⚡ Hızlı Risk Profilleri")
    p1, p2, p3 = st.sidebar.columns(3)
    p1.button("🟢 Düşük", on_click=_apply_preset, args=("safe",), use_container_width=True)
    p2.button("🟡 Orta", on_click=_apply_preset, args=("standard",), use_container_width=True)
    p3.button("🔴 Risk", on_click=_apply_preset, args=("high_risk",), use_container_width=True)

    st.sidebar.divider()
    st.sidebar.markdown("#### 📋 Poliçe Risk Parametreleri")
    driv_age = st.sidebar.slider("Sürücü Yaşı (driv_age)", 18, 90, key="driv_age")
    bonus_malus = st.sidebar.slider("Bonus-Malus Katsayısı", 50, 230, key="bonus_malus")
    veh_power = st.sidebar.slider("Araç Gücü Sınıfı (veh_power)", 4, 15, key="veh_power")
    veh_age = st.sidebar.slider("Araç Yaşı (veh_age)", 0, 30, key="veh_age")
    density = st.sidebar.number_input("Nüfus Yoğunluğu (density)", 1.0, 30000.0, step=100.0, key="density")
    area_code = st.sidebar.selectbox("Bölge Yoğunluk Sınıfı (area_code)", ["A", "B", "C", "D", "E", "F"], key="area_code")
    veh_brand = st.sidebar.selectbox(
        "Araç Markası (veh_brand)",
        ["B1", "B2", "B3", "B4", "B5", "B6", "B10", "B11", "B12", "B13", "B14"],
        key="veh_brand",
    )
    veh_gas = st.sidebar.selectbox("Yakıt Tipi (veh_gas)", ["Regular", "Diesel"], key="veh_gas")
    region_code = st.sidebar.selectbox(
        "Bölge (region_code)",
        sorted(REGION_NAME_MAP.keys()),
        key="region_code",
        format_func=lambda c: f"{c} — {REGION_NAME_MAP[c]}",
    )
    exposure = st.sidebar.slider("Poliçe Süresi (exposure)", 0.1, 1.0, 1.0, 0.05)
    expense_loading = st.sidebar.slider("Gider & Kâr Yükü (loading)", 0.0, 0.50, 0.25, 0.05)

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
    # TAB 1: Quote Comparison & Local SHAP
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

        st.markdown('<div class="ins-section-title">🏷️ Karşılaştırmalı Teknik Prim Teklifleri</div>', unsafe_allow_html=True)
        st.markdown(render_quote_cards_html(scored, exposure, expense_loading, theme), unsafe_allow_html=True)

        col_left, col_right = st.columns([1.38, 1.0])
        with col_left:
            st.markdown('<div class="ins-section-title">🔍 Lokal SHAP Risk Sürücüleri (Top 10 — XGBoost Frekans)</div>', unsafe_allow_html=True)
            top_local = scored["local_shap_df"].head(10).sort_values("shap_value", ascending=True)
            bar_colors = [theme["danger"] if v > 0 else theme["teal"] for v in top_local["shap_value"]]
            fig_shap = go.Figure(
                go.Bar(
                    x=top_local["shap_value"],
                    y=top_local["feature"],
                    orientation="h",
                    marker_color=bar_colors,
                    text=[f"{v:+.4f}" for v in top_local["shap_value"]],
                    textposition="outside",
                    textfont={"color": theme["text"], "size": 11},
                )
            )
            fig_shap.update_layout(
                xaxis_title="SHAP Katkısı (Kırmızı: Risk ↑ | Yeşil: Risk ↓)",
                title=None,
            )
            max_abs = float(top_local["shap_value"].abs().max()) if not top_local.empty else 0.5
            pad = max(max_abs * 0.42, 0.12)
            fig_shap.update_xaxes(range=[float(top_local["shap_value"].min()) - pad, float(top_local["shap_value"].max()) + pad])
            fig_shap.update_traces(cliponaxis=False)
            st.plotly_chart(style_plotly_fig(fig_shap, theme, height=390), use_container_width=True, config={"displayModeBar": False})

        with col_right:
            st.markdown('<div class="ins-section-title">⚖️ Özet Risk Profili & Faktör Detayları</div>', unsafe_allow_html=True)
            xgb_res, glm_res = scored["xgboost"], scored["glm"]
            comp_rows = [
                {"metric": "Yıllık Frekans", "xgb": f"{xgb_res['frequency'] * 100:.2f}%", "glm": f"{glm_res['frequency'] * 100:.2f}%"},
                {"metric": "Hasar Olasılığı", "xgb": f"{xgb_res['claim_probability'] * 100:.2f}%", "glm": f"{glm_res['claim_probability'] * 100:.2f}%"},
                {"metric": "Beklenen Şiddet", "xgb": f"€{xgb_res['severity']:,.0f}", "glm": f"€{glm_res['severity']:,.0f}"},
                {"metric": "Yıllık Saf Prim", "xgb": f"€{xgb_res['pure_premium']:,.2f}", "glm": f"€{glm_res['pure_premium']:,.2f}"},
                {"metric": "Beklenen Hasar", "xgb": f"€{xgb_res['expected_loss']:,.2f}", "glm": f"€{glm_res['expected_loss']:,.2f}"},
                {"metric": "Ticari Teknik Teklif", "xgb": f"€{xgb_res['technical_quote']:,.2f}", "glm": f"€{glm_res['technical_quote']:,.2f}"},
            ]
            st.markdown(render_comparison_table_html(comp_rows), unsafe_allow_html=True)
            with st.expander("Tüm Lokal SHAP Değerlerini Göster"):
                st.dataframe(scored["local_shap_df"], use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # TAB 2: Executive BI & SQL DW KPIs
    # ------------------------------------------------------------------
    with tab_bi:
        st.markdown('<div class="ins-section-title">📊 Portföy Genel KPI Özeti (`vw_portfolio_kpi_summary`)</div>', unsafe_allow_html=True)
        lr_val = float(port_row["loss_ratio"])
        lr_tone = "pos" if lr_val <= 0.85 else ("warn" if lr_val <= 1.0 else "neg")
        bi_cards = [
            {"label": "Poliçe Sayısı", "value": f"{int(port_row['policy_count']):,}", "delta": "Aktif Yıldız Şema", "accent": theme["primary"], "tone": "info"},
            {"label": "Toplam Exposure", "value": f"{float(port_row['total_exposure']):,.0f}", "delta": "Poliçe-Yıl (≤1.0)", "accent": theme["secondary"], "tone": "info"},
            {"label": "Hasar Frekansı", "value": f"{float(port_row['claim_frequency']) * 100:.2f}%", "delta": f"{int(port_row['total_claims']):,} hasar", "accent": theme["teal"], "tone": "pos"},
            {"label": "Hasar Şiddeti", "value": f"€{float(port_row['claim_severity']):,.0f}", "delta": f"Saf Prim: €{float(port_row['pure_premium']):,.2f}", "accent": theme["accent"], "tone": "warn"},
            {"label": "Loss Ratio", "value": f"{lr_val * 100:.2f}%", "delta": f"Hedef Farkı: {(lr_val - 0.85) * 100:+.1f} pp", "accent": theme["positive"] if lr_tone == "pos" else theme["danger"], "tone": lr_tone},
        ]
        st.markdown(render_kpi_grid_html(bi_cards, theme), unsafe_allow_html=True)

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
            fig_reg.add_vline(x=0.85, line_dash="dash", line_color=theme["teal"], annotation_text="Hedef 0.85")
            st.plotly_chart(style_plotly_fig(fig_reg, theme, height=420), use_container_width=True)

        with b2:
            fig_tr = px.line(
                trend_df,
                x="year_month",
                y="rolling_3m_loss_ratio",
                markers=True,
                title="Aylık 3A Hareketli Ortalama Loss Ratio",
                labels={"year_month": "Yıl-Ay", "rolling_3m_loss_ratio": "3A Ort. Loss Ratio"},
                color_discrete_sequence=[theme["primary"]],
            )
            fig_tr.add_hline(y=0.85, line_dash="dash", line_color=theme["teal"], annotation_text="Hedef 0.85")
            st.plotly_chart(style_plotly_fig(fig_tr, theme, height=420), use_container_width=True)

        if demo_mode:
            st.caption("Kaynak: Otomatik üretilmiş sentetik demo SQLite veri ambarı (1,200 poliçe).")
        st.markdown('<div class="ins-section-title">🖼️ Power BI Stilinde Yönetici Dashboard Görselleri (`bi/screenshots/`)</div>', unsafe_allow_html=True)
        for shot_name, caption in [
            ("01_executive_kpi_overview.png", "Yönetici KPI Özeti & Aylık Trend (678,013 freMTPL2 Poliçe)"),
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
        st.markdown('<div class="ins-section-title">🧮 What-If Tarife & Elastikiyet Simülatörü</div>', unsafe_allow_html=True)
        if active_modeling_path.exists():
            sim_df = _cached_simulator_df(str(active_modeling_path))
            s1, s2, s3, s4, s5 = st.columns(5)
            d10_chg = s1.slider("D10 Risk Dilimi Artışı (%)", -10, 50, 20) / 100.0
            d9_chg = s2.slider("D9 Risk Dilimi Artışı (%)", -10, 40, 10) / 100.0
            young_chg = s3.slider("Genç Sürücü (<25) Ek (%)", 0, 40, 15) / 100.0
            malus_chg = s4.slider("Malus (≥100) Ek (%)", 0, 40, 10) / 100.0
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
            sim_cards = [
                {"label": "Mevcut Loss Ratio", "value": f"{base_s['loss_ratio'] * 100:.2f}%", "delta": "Hedef: 85.0%", "accent": theme["secondary"], "tone": "info"},
                {"label": "Simüle Loss Ratio", "value": f"{new_s['loss_ratio'] * 100:.2f}%", "delta": f"{new_s['loss_ratio_delta_pp']:+.2f} pp değişim", "accent": theme["positive"] if new_s["loss_ratio_delta_pp"] <= 0 else theme["danger"], "tone": "pos" if new_s["loss_ratio_delta_pp"] <= 0 else "neg"},
                {"label": "Kalan Portföy (Retention)", "value": f"{new_s['retention_rate'] * 100:.2f}%", "delta": f"{new_s['exposure']:,.0f} exp.", "accent": theme["teal"], "tone": "info"},
                {"label": "Teknik Kâr / Marj", "value": f"€{new_s['underwriting_margin']:,.0f}", "delta": f"Baz: €{base_s['underwriting_margin']:,.0f}", "accent": theme["accent"], "tone": "pos" if new_s["underwriting_margin"] >= base_s["underwriting_margin"] else "warn"},
            ]
            st.markdown(render_kpi_grid_html(sim_cards, theme), unsafe_allow_html=True)

            d_comp = sim_res["decile_comparison"]
            fig_sim = go.Figure()
            fig_sim.add_bar(x=d_comp["decile"], y=d_comp["base_loss_ratio_pct"], name="Baz Loss Ratio (%)", marker_color=theme["secondary"])
            fig_sim.add_bar(x=d_comp["decile"], y=d_comp["new_loss_ratio_pct"], name="Simüle Loss Ratio (%)", marker_color=theme["teal"])
            fig_sim.add_hline(y=85.0, line_dash="dash", line_color=theme["accent"], annotation_text="Hedef 85%")
            fig_sim.update_layout(
                barmode="group",
                title="Risk Dilimi Bazında Loss Ratio Değişimi",
                xaxis_title="Risk Dilimi (Decile)",
                yaxis_title="Loss Ratio (%)",
            )
            st.plotly_chart(style_plotly_fig(fig_sim, theme, height=390), use_container_width=True)
        else:
            st.info("Simülatör için model veri seti gerekli.")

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

            gov_cards = [
                {"label": "2023→2024 Score PSI", "value": f"{t_score['psi']:.5f}", "delta": t_score["status"], "accent": theme["positive"], "tone": "pos"},
                {"label": "Stress-Shift Score PSI", "value": f"{s_score['psi']:.5f}", "delta": s_score["status"], "accent": theme["danger"], "tone": "neg"},
                {"label": "SIU Yüksek Öncelik", "value": f"{ft['high_priority_count']:,}", "delta": f"Orta: {ft['medium_priority_count']:,} vaka", "accent": theme["accent"], "tone": "warn"},
                {"label": "SIU Kuyruk Tutarı", "value": f"€{ft['high_priority_amount']:,.0f}", "delta": f"{ft['total_claim_policies']:,} hasarlı poliçe", "accent": theme["primary"], "tone": "info"},
            ]
            st.markdown(render_kpi_grid_html(gov_cards, theme), unsafe_allow_html=True)

            gov_img = FIGURES_DIR / "governance_psi_and_calibration.png"
            if gov_img.exists():
                st.image(str(gov_img), caption="PSI/CSI Drift & Segment A/E Kalibrasyonu", use_container_width=True)

            st.markdown('<div class="ins-section-title">🚨 SIU Hasar Anomali İnceleme Kuyruğu (İlk 15 Yüksek Öncelikli Vaka)</div>', unsafe_allow_html=True)
            if ft["top_cases"]:
                st.dataframe(pd.DataFrame(ft["top_cases"]), use_container_width=True, hide_index=True)

            st.markdown('<div class="ins-section-title">📐 Segment A/E Kalibrasyon Tablosu (`driv_age_band`)</div>', unsafe_allow_html=True)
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
            st.markdown('<div class="ins-section-title">🏆 Bileşik Saf Prim & Tweedie Karşılaştırması (Test Seti)</div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(metrics["combined_pure_premium"]).T.reset_index(names="model"), use_container_width=True, hide_index=True)

            m_left, m_right = st.columns(2)
            with m_left:
                st.markdown('<div class="ins-section-title">Frekans Modelleri</div>', unsafe_allow_html=True)
                st.dataframe(pd.DataFrame(metrics["frequency_models"]).T.reset_index(names="model"), use_container_width=True, hide_index=True)
            with m_right:
                st.markdown('<div class="ins-section-title">Şiddet Modelleri</div>', unsafe_allow_html=True)
                st.dataframe(pd.DataFrame(metrics["severity_models"]).T.reset_index(names="model"), use_container_width=True, hide_index=True)

            if metrics.get("cv_stability"):
                st.markdown('<div class="ins-section-title">5-Fold Çapraz Doğrulama Kararlılığı (Eğitim Seti İçi)</div>', unsafe_allow_html=True)
                st.dataframe(pd.DataFrame(metrics["cv_stability"]).T.reset_index(names="model"), use_container_width=True, hide_index=True)

            lift_df = pd.DataFrame(metrics["decile_lift_xgboost"])
            fig_lift = go.Figure()
            fig_lift.add_bar(x=lift_df["decile"], y=lift_df["actual_pure_premium"], name="Gerçek Saf Prim", marker_color=theme["primary"])
            fig_lift.add_bar(x=lift_df["decile"], y=lift_df["pred_pure_premium"], name="XGBoost Tahmini", marker_color=theme["accent"])
            fig_lift.update_layout(
                barmode="group",
                title="XGBoost Bileşik Saf Prim — Decile Lift (7.21× D10/D1)",
                xaxis_title="Risk Dilimi (Decile)",
                yaxis_title="Saf Prim (€)",
            )
            st.plotly_chart(style_plotly_fig(fig_lift, theme, height=370), use_container_width=True)
        else:
            st.info("`reports/model_metrics.json` bulunamadı.")

        st.markdown('<div class="ins-section-title">🖼️ Double-Lift, Lorenz/Gini & Global SHAP Görselleri</div>', unsafe_allow_html=True)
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
