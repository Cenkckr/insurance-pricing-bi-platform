"""Aurelia Assurance interactive actuarial pricing workbench (100% native Plotly, EN/TR)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.i18n import t, translate_fuel, translate_status
from app.theme import (
    build_theme_css,
    get_theme,
    render_data_table_html,
    render_header_html,
    render_kpi_grid_html,
    render_quote_cards_html,
    render_sidebar_brand_html,
    render_topbar_brand_html,
    style_plotly_fig,
)
from src.bi_export import BM_BAND_ORDER, DRIV_AGE_ORDER, load_dw_views_and_tables
from src.config import (
    DEFAULT_PRICE_ELASTICITY,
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
    page_title="Aurelia Assurance — Motor Actuarial Pricing",
    page_icon=":material/shield:",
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

PLOT_CONFIG = {"displayModeBar": False}


def _apply_preset(preset_key: str) -> None:
    for k, v in PROFILE_PRESETS[preset_key].items():
        st.session_state[k] = v


def _init_profile_state() -> None:
    st.session_state.setdefault("active_lang", "EN")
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

    dark_mode = bool(st.session_state.get("dark_mode", False))
    theme = get_theme(dark_mode)

    # Top utility bar: resolve EN/TR switcher before rendering sidebar labels
    top_left, top_right = st.columns([6.4, 1.6], vertical_alignment="center")
    with top_right:
        selected_lang = st.segmented_control(
            "Language",
            options=["EN", "TR"],
            default=st.session_state.get("active_lang", "EN"),
            selection_mode="single",
            label_visibility="collapsed",
            key="lang_control",
        )
        if selected_lang in ("EN", "TR"):
            st.session_state["active_lang"] = selected_lang
    lang = str(st.session_state["active_lang"])
    with top_left:
        st.markdown(render_topbar_brand_html(theme, lang), unsafe_allow_html=True)

    # Sidebar brand & dark mode toggle
    st.sidebar.markdown(render_sidebar_brand_html(theme, lang), unsafe_allow_html=True)
    dark_mode = st.sidebar.toggle(t("dark_mode", lang), value=dark_mode, key="dark_mode")
    theme = get_theme(dark_mode)
    st.markdown(build_theme_css(theme), unsafe_allow_html=True)

    # Resolve artifacts (full local freMTPL2 vs lightweight cloud demo)
    models_ok, dw_ok = _artifacts_ready()
    if models_ok and dw_ok:
        active_models_dir = MODELS_DIR
        active_db_url = get_database_url()
        active_modeling_path = MODELING_DATASET_PATH
        demo_mode = False
    else:
        with st.spinner(t("init_demo", lang)):
            demo = _cached_cloud_demo()
        active_models_dir = Path(demo["models_dir"])
        active_db_url = str(demo["db_url"])
        active_modeling_path = Path(demo["modeling_path"])
        demo_mode = True

    views = _cached_dw_views(active_db_url)
    port_row = views["vw_portfolio_kpi_summary"].iloc[0]
    portfolio_avg_pp = float(port_row["pure_premium"])
    policy_count_label = f"{int(port_row['policy_count']):,}"

    st.markdown(render_header_html(theme, dark_mode, demo_mode, policy_count_label, lang), unsafe_allow_html=True)

    # Sidebar Quick Presets & Underwriting Inputs
    st.sidebar.markdown(t("presets_title", lang))
    p1, p2, p3 = st.sidebar.columns(3)
    p1.button(t("preset_safe", lang), on_click=_apply_preset, args=("safe",), use_container_width=True)
    p2.button(t("preset_standard", lang), on_click=_apply_preset, args=("standard",), use_container_width=True)
    p3.button(t("preset_high", lang), on_click=_apply_preset, args=("high_risk",), use_container_width=True)

    st.sidebar.divider()
    st.sidebar.markdown(t("uw_title", lang))
    driv_age = st.sidebar.slider(t("inp_driv_age", lang), 18, 90, key="driv_age")
    bonus_malus = st.sidebar.slider(t("inp_bonus_malus", lang), 50, 230, key="bonus_malus")
    veh_power = st.sidebar.slider(t("inp_veh_power", lang), 4, 15, key="veh_power")
    veh_age = st.sidebar.slider(t("inp_veh_age", lang), 0, 30, key="veh_age")
    density = st.sidebar.number_input(t("inp_density", lang), 1.0, 30000.0, step=100.0, key="density")
    area_code = st.sidebar.selectbox(t("inp_area_code", lang), ["A", "B", "C", "D", "E", "F"], key="area_code")
    veh_brand = st.sidebar.selectbox(
        t("inp_veh_brand", lang),
        ["B1", "B2", "B3", "B4", "B5", "B6", "B10", "B11", "B12", "B13", "B14"],
        key="veh_brand",
    )
    veh_gas = st.sidebar.selectbox(
        t("inp_veh_gas", lang),
        ["Regular", "Diesel"],
        key="veh_gas",
        format_func=lambda v: translate_fuel(v, lang),
    )
    region_code = st.sidebar.selectbox(
        t("inp_region_code", lang),
        sorted(REGION_NAME_MAP.keys()),
        key="region_code",
        format_func=lambda c: f"{c} - {REGION_NAME_MAP[c]}",
    )
    exposure = st.sidebar.slider(t("inp_exposure", lang), 0.1, 1.0, 1.0, 0.05)
    expense_loading = st.sidebar.slider(t("inp_loading", lang), 0.0, 0.50, 0.25, 0.05)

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
            t("tab_score", lang),
            t("tab_bi", lang),
            t("tab_sim", lang),
            t("tab_gov", lang),
            t("tab_model", lang),
        ]
    )

    # ------------------------------------------------------------------
    # TAB 1: Policy Pricing & Local SHAP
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

        st.markdown(f'<div class="ed-section">{t("sec_quotes", lang)}</div>', unsafe_allow_html=True)
        st.markdown(render_quote_cards_html(scored, exposure, expense_loading, theme, lang), unsafe_allow_html=True)

        c_left, c_right = st.columns([1.35, 1.0])
        with c_left:
            st.markdown(f'<div class="ed-section">{t("sec_local_shap", lang)}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="ed-section-sub">{t("sec_local_shap_sub", lang)}</div>', unsafe_allow_html=True)
            top_local = scored["local_shap_df"].head(10).sort_values("shap_value", ascending=True)
            bar_colors = [theme["danger"] if v > 0 else theme["positive"] for v in top_local["shap_value"]]
            fig_shap = go.Figure(
                go.Bar(
                    x=top_local["shap_value"],
                    y=top_local["feature"],
                    orientation="h",
                    marker_color=bar_colors,
                    text=[f"{v:+.4f}" for v in top_local["shap_value"]],
                    textposition="outside",
                    textfont={"family": "IBM Plex Mono, monospace", "color": theme["text"], "size": 10.5},
                    cliponaxis=False,
                )
            )
            max_abs = float(top_local["shap_value"].abs().max()) if not top_local.empty else 0.5
            pad = max(max_abs * 0.36, 0.10)
            fig_shap.update_layout(xaxis_title=t("shap_x_title", lang))
            fig_shap.update_xaxes(range=[float(top_local["shap_value"].min()) - pad, float(top_local["shap_value"].max()) + pad])
            st.plotly_chart(
                style_plotly_fig(fig_shap, theme, height=370, margin={"l": 16, "r": 24, "t": 18, "b": 44}),
                use_container_width=True,
                config=PLOT_CONFIG,
            )

        with c_right:
            st.markdown(f'<div class="ed-section">{t("sec_breakdown", lang)}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="ed-section-sub">{t("sec_breakdown_sub", lang)}</div>', unsafe_allow_html=True)
            xgb_r, glm_r = scored["xgboost"], scored["glm"]
            tw_r = scored.get("xgboost_tweedie")
            headers = [t("col_metric", lang), "XGBoost", "GLM"] + (["Tweedie"] if tw_r else [])
            rows = [
                [t("row_ann_freq", lang), f"{xgb_r['frequency'] * 100:.2f}%", f"{glm_r['frequency'] * 100:.2f}%"] + (["-"] if tw_r else []),
                [t("row_claim_prob", lang), f"{xgb_r['claim_probability'] * 100:.2f}%", f"{glm_r['claim_probability'] * 100:.2f}%"] + (["-"] if tw_r else []),
                [t("row_exp_sev", lang), f"€{xgb_r['severity']:,.0f}", f"€{glm_r['severity']:,.0f}"] + (["-"] if tw_r else []),
                [t("row_pure_prem", lang), f"€{xgb_r['pure_premium']:,.2f}", f"€{glm_r['pure_premium']:,.2f}"] + ([f"€{tw_r['pure_premium']:,.2f}"] if tw_r else []),
                [t("row_exp_loss", lang), f"€{xgb_r['expected_loss']:,.2f}", f"€{glm_r['expected_loss']:,.2f}"] + ([f"€{tw_r['expected_loss']:,.2f}"] if tw_r else []),
                [t("row_tech_quote", lang), f"€{xgb_r['technical_quote']:,.2f}", f"€{glm_r['technical_quote']:,.2f}"] + ([f"€{tw_r['technical_quote']:,.2f}"] if tw_r else []),
            ]
            st.markdown(
                render_data_table_html(headers, rows, theme, right_align_cols=set(range(1, len(headers))), lang=lang),
                unsafe_allow_html=True,
            )
            with st.expander(t("exp_all_shap", lang)):
                shap_rows = [
                    [str(r["feature"]), f"{float(r['feature_value']):,.2f}", f"{float(r['shap_value']):+.5f}"]
                    for _, r in scored["local_shap_df"].iterrows()
                ]
                st.markdown(
                    render_data_table_html([t("col_feature", lang), t("col_value", lang), "SHAP"], shap_rows, theme, right_align_cols={1, 2}, lang=lang),
                    unsafe_allow_html=True,
                )

    # ------------------------------------------------------------------
    # TAB 2: Portfolio BI (100% Native Interactive Plotly)
    # ------------------------------------------------------------------
    with tab_bi:
        lr_val = float(port_row["loss_ratio"])
        lr_tone = "pos" if lr_val <= 0.85 else ("warn" if lr_val <= 1.0 else "neg")
        bi_cards = [
            {"label": t("kpi_policies", lang), "value": f"{int(port_row['policy_count']):,}", "delta": t("kpi_policies_delta", lang), "tone": "info"},
            {"label": t("kpi_exposure", lang), "value": f"{float(port_row['total_exposure']):,.0f}", "delta": t("kpi_exposure_delta", lang), "tone": "info"},
            {"label": t("kpi_freq", lang), "value": f"{float(port_row['claim_frequency']) * 100:.2f}%", "delta": t("kpi_freq_delta", lang, claims=int(port_row["total_claims"])), "tone": "pos"},
            {"label": t("kpi_sev", lang), "value": f"€{float(port_row['claim_severity']):,.0f}", "delta": t("kpi_sev_delta", lang, pp=float(port_row["pure_premium"])), "tone": "warn"},
            {"label": t("kpi_lr", lang), "value": f"{lr_val * 100:.2f}%", "delta": t("kpi_lr_delta", lang, diff=(lr_val - 0.85) * 100), "tone": lr_tone},
        ]
        st.markdown(render_kpi_grid_html(bi_cards, theme), unsafe_allow_html=True)

        reg_df = views["vw_region_kpi"].copy()
        trend_df = views["vw_monthly_kpi_trend"].sort_values("year_month").copy()
        seg_df = views["vw_risk_segment_kpi"].copy()

        # Row 1: Monthly Claims + Rolling 3M LR  |  YTD Cumulative YoY
        r1a, r1b = st.columns([1.35, 1.0])
        with r1a:
            fig_m = make_subplots(specs=[[{"secondary_y": True}]])
            fig_m.add_trace(
                go.Bar(
                    x=trend_df["year_month"],
                    y=trend_df["total_claim_amount"] / 1e6,
                    name=t("leg_claim_amt", lang),
                    marker_color=theme["primary"],
                    opacity=0.82,
                ),
                secondary_y=False,
            )
            fig_m.add_trace(
                go.Scatter(
                    x=trend_df["year_month"],
                    y=trend_df["rolling_3m_loss_ratio"] * 100.0,
                    name=t("leg_rolling_lr", lang),
                    mode="lines+markers",
                    line={"color": theme["danger"], "width": 2.1},
                    marker={"size": 5},
                ),
                secondary_y=True,
            )
            fig_m.add_hline(y=85.0, line_dash="dash", line_color=theme["secondary"], secondary_y=True)
            fig_m.update_layout(title=t("ch_monthly_title", lang))
            fig_m.update_yaxes(title_text="€M", secondary_y=False, gridcolor=theme["grid_line"], tickfont={"color": theme["muted"]})
            fig_m.update_yaxes(title_text=t("ax_lr_pct", lang), secondary_y=True, showgrid=False, tickfont={"color": theme["danger"]})
            st.plotly_chart(style_plotly_fig(fig_m, theme, height=345), use_container_width=True, config=PLOT_CONFIG)

        with r1b:
            fig_ytd = go.Figure()
            for idx, (yr, grp) in enumerate(trend_df.groupby("year")):
                gs = grp.sort_values("month")
                fig_ytd.add_trace(
                    go.Scatter(
                        x=gs["month"],
                        y=gs["ytd_claim_amount"] / 1e6,
                        name=f"YTD {int(yr)}",
                        mode="lines+markers",
                        line={"color": theme["secondary"] if idx == 0 else theme["primary"], "width": 2.2},
                    )
                )
            fig_ytd.update_layout(title=t("ch_ytd_title", lang), xaxis_title=t("ax_month", lang), yaxis_title=t("ax_cum_m", lang))
            st.plotly_chart(style_plotly_fig(fig_ytd, theme, height=345), use_container_width=True, config=PLOT_CONFIG)

        # Row 2: Regional Loss Ratio  |  Frequency vs Severity Bubble
        selected_regions = st.multiselect(
            t("flt_regions", lang),
            options=reg_df["region_code"].tolist(),
            default=reg_df["region_code"].head(12).tolist(),
        )
        filtered_reg = reg_df[reg_df["region_code"].isin(selected_regions)] if selected_regions else reg_df

        r2a, r2b = st.columns(2)
        with r2a:
            rf = filtered_reg.sort_values("loss_ratio", ascending=True)
            fig_reg = go.Figure(
                go.Bar(
                    x=rf["loss_ratio"] * 100.0,
                    y=rf["region_name"],
                    orientation="h",
                    marker_color=[
                        theme["danger"] if v > 1.0 else (theme["warning"] if v > 0.85 else theme["positive"])
                        for v in rf["loss_ratio"]
                    ],
                    text=[f"{v * 100:.1f}%" for v in rf["loss_ratio"]],
                    textposition="outside",
                    textfont={"family": "IBM Plex Mono, monospace", "color": theme["text"], "size": 10},
                    cliponaxis=False,
                )
            )
            fig_reg.add_vline(x=85.0, line_dash="dash", line_color=theme["secondary"])
            fig_reg.update_layout(title=t("ch_reg_lr_title", lang), xaxis_title=t("ax_loss_ratio_pct", lang))
            st.plotly_chart(
                style_plotly_fig(fig_reg, theme, height=380, margin={"l": 16, "r": 46, "t": 46, "b": 38}),
                use_container_width=True,
                config=PLOT_CONFIG,
            )

        with r2b:
            fig_bub = go.Figure(
                go.Scatter(
                    x=filtered_reg["claim_frequency"] * 100.0,
                    y=filtered_reg["claim_severity"],
                    mode="markers+text",
                    text=filtered_reg["region_code"],
                    textposition="top center",
                    textfont={"size": 9.5, "color": theme["muted"]},
                    marker={
                        "size": np.clip(filtered_reg["exposure_share"].to_numpy(dtype=float) * 300.0, 12.0, 44.0),
                        "color": filtered_reg["loss_ratio"] * 100.0,
                        "colorscale": "RdYlGn_r",
                        "showscale": True,
                        "colorbar": {"title": t("ax_lr_pct", lang), "tickfont": {"color": theme["muted"]}},
                        "line": {"color": theme["border_strong"], "width": 1},
                    },
                )
            )
            fig_bub.update_layout(
                title=t("ch_bub_title", lang),
                xaxis_title=t("ax_freq_pct", lang),
                yaxis_title=t("ax_sev_eur", lang),
            )
            st.plotly_chart(style_plotly_fig(fig_bub, theme, height=380), use_container_width=True, config=PLOT_CONFIG)

        # Row 3: Interactive Risk Segment Heatmaps (Age x Bonus-Malus)
        agg = (
            seg_df.groupby(["driv_age_band", "bonus_malus_band"], as_index=False)
            .agg(
                total_exposure=("total_exposure", "sum"),
                total_claims=("total_claims", "sum"),
                total_claim_amount=("total_claim_amount", "sum"),
                total_estimated_premium=("total_estimated_premium", "sum"),
            )
        )
        agg["freq_pct"] = (agg["total_claims"] / agg["total_exposure"].replace(0, np.nan)) * 100.0
        agg["lr_pct"] = (agg["total_claim_amount"] / agg["total_estimated_premium"].replace(0, np.nan)) * 100.0
        age_order = [a for a in DRIV_AGE_ORDER if a in set(agg["driv_age_band"])]
        bm_order = [b for b in BM_BAND_ORDER if b in set(agg["bonus_malus_band"])]
        freq_piv = agg.pivot(index="driv_age_band", columns="bonus_malus_band", values="freq_pct").reindex(index=age_order, columns=bm_order)
        lr_piv = agg.pivot(index="driv_age_band", columns="bonus_malus_band", values="lr_pct").reindex(index=age_order, columns=bm_order)

        r3a, r3b = st.columns(2)
        with r3a:
            freq_scale = (
                [[0.0, theme["surface"]], [0.45, "#176B52"], [1.0, "#4ADE9B"]]
                if dark_mode
                else [[0.0, "#F6F4EE"], [0.45, "#52A88B"], [1.0, "#0E4D3B"]]
            )
            fig_hf = go.Figure(
                go.Heatmap(
                    z=freq_piv.to_numpy(dtype=float),
                    x=bm_order,
                    y=age_order,
                    colorscale=freq_scale,
                    text=np.round(freq_piv.to_numpy(dtype=float), 1),
                    texttemplate="%{text}%",
                    textfont={"family": "IBM Plex Mono, monospace", "size": 11, "color": theme["text"]},
                )
            )
            fig_hf.update_layout(title=t("ch_hf_title", lang), xaxis_title=t("ax_bm_band", lang), yaxis_title=t("ax_driv_age", lang))
            st.plotly_chart(style_plotly_fig(fig_hf, theme, height=330), use_container_width=True, config=PLOT_CONFIG)

        with r3b:
            fig_hl = go.Figure(
                go.Heatmap(
                    z=lr_piv.to_numpy(dtype=float),
                    x=bm_order,
                    y=age_order,
                    colorscale="RdYlGn_r",
                    zmid=100.0,
                    text=np.round(lr_piv.to_numpy(dtype=float), 1),
                    texttemplate="%{text}%",
                    textfont={"family": "IBM Plex Mono, monospace", "size": 11},
                )
            )
            fig_hl.update_layout(title=t("ch_hl_title", lang), xaxis_title=t("ax_bm_band", lang), yaxis_title=t("ax_driv_age", lang))
            st.plotly_chart(style_plotly_fig(fig_hl, theme, height=330), use_container_width=True, config=PLOT_CONFIG)

    # ------------------------------------------------------------------
    # TAB 3: Tariff Simulator
    # ------------------------------------------------------------------
    with tab_sim:
        st.markdown(f'<div class="ed-section">{t("sec_sim", lang)}</div>', unsafe_allow_html=True)
        if active_modeling_path.exists():
            sim_df = _cached_simulator_df(str(active_modeling_path))
            s1, s2, s3, s4, s5 = st.columns(5)
            d10_chg = s1.slider(t("sim_d10", lang), -10, 50, 20) / 100.0
            d9_chg = s2.slider(t("sim_d9", lang), -10, 40, 10) / 100.0
            young_chg = s3.slider(t("sim_young", lang), 0, 40, 15) / 100.0
            malus_chg = s4.slider(t("sim_malus", lang), 0, 40, 10) / 100.0
            elasticity = s5.slider(t("sim_elast", lang), -1.0, 0.0, DEFAULT_PRICE_ELASTICITY, 0.05)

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
                {"label": t("kpi_base_lr", lang), "value": f"{base_s['loss_ratio'] * 100:.2f}%", "delta": t("kpi_target_lr", lang), "tone": "info"},
                {"label": t("kpi_sim_lr", lang), "value": f"{new_s['loss_ratio'] * 100:.2f}%", "delta": f"{new_s['loss_ratio_delta_pp']:+.2f} pp", "tone": "pos" if new_s["loss_ratio_delta_pp"] <= 0 else "neg"},
                {"label": t("kpi_retention", lang), "value": f"{new_s['retention_rate'] * 100:.2f}%", "delta": t("kpi_ret_delta", lang, exp=new_s["exposure"]), "tone": "info"},
                {"label": t("kpi_margin", lang), "value": f"€{new_s['underwriting_margin']:,.0f}", "delta": t("kpi_margin_delta", lang, base=base_s["underwriting_margin"]), "tone": "pos" if new_s["underwriting_margin"] >= base_s["underwriting_margin"] else "warn"},
            ]
            st.markdown(render_kpi_grid_html(sim_cards, theme), unsafe_allow_html=True)

            dc = sim_res["decile_comparison"]
            fig_sim = go.Figure()
            fig_sim.add_bar(x=dc["decile"], y=dc["base_loss_ratio_pct"], name=t("leg_base_lr", lang), marker_color=theme["subtle"])
            fig_sim.add_bar(x=dc["decile"], y=dc["new_loss_ratio_pct"], name=t("leg_sim_lr", lang), marker_color=theme["primary"])
            fig_sim.add_hline(y=85.0, line_dash="dash", line_color=theme["secondary"])
            fig_sim.update_layout(barmode="group", title=t("ch_sim_title", lang), xaxis_title=t("ax_decile", lang), yaxis_title=t("ax_loss_ratio_pct", lang))
            st.plotly_chart(style_plotly_fig(fig_sim, theme, height=370), use_container_width=True, config=PLOT_CONFIG)

            dec_rows = [
                [f"D{int(r['decile'])}", f"{float(r['base_loss_ratio_pct']):.1f}%", f"{float(r['new_loss_ratio_pct']):.1f}%", f"{float(r['new_loss_ratio_pct']) - float(r['base_loss_ratio_pct']):+.1f} pp"]
                for _, r in dc.iterrows()
            ]
            st.markdown(
                render_data_table_html(
                    [t("col_decile", lang), t("col_base_lr", lang), t("col_sim_lr", lang), t("col_delta", lang)],
                    dec_rows,
                    theme,
                    right_align_cols={1, 2, 3},
                    lang=lang,
                ),
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------------------
    # TAB 4: Governance & SIU (100% Native Interactive Plotly)
    # ------------------------------------------------------------------
    with tab_gov:
        gov_path = REPORTS_DIR / "governance_metrics.json"
        if gov_path.exists():
            gov = json.loads(gov_path.read_text(encoding="utf-8"))
            t_block = gov["temporal_2023_vs_2024"]
            s_block = gov["stress_shift_verification"]
            ft = gov["fraud_triage"]

            gov_cards = [
                {"label": t("kpi_psi_temp", lang), "value": f"{t_block['score_psi']['psi']:.5f}", "delta": translate_status(t_block["score_psi"]["status"], lang), "tone": "pos"},
                {"label": t("kpi_psi_stress", lang), "value": f"{s_block['score_psi']['psi']:.5f}", "delta": translate_status(s_block["score_psi"]["status"], lang), "tone": "neg"},
                {"label": t("kpi_siu_high", lang), "value": f"{ft['high_priority_count']:,}", "delta": t("kpi_siu_med", lang, n=ft["medium_priority_count"]), "tone": "warn"},
                {"label": t("kpi_siu_vol", lang), "value": f"€{ft['high_priority_amount']:,.0f}", "delta": t("kpi_siu_claims", lang, n=ft["total_claim_policies"]), "tone": "info"},
            ]
            st.markdown(render_kpi_grid_html(gov_cards, theme), unsafe_allow_html=True)

            ga, gb = st.columns(2)
            with ga:
                feats = list(t_block["feature_csi"].keys())
                labels = ["score_pp"] + feats
                base_psi = [float(t_block["score_psi"]["psi"])] + [float(t_block["feature_csi"][f]["psi"]) for f in feats]
                stress_psi = [float(s_block["score_psi"]["psi"])] + [float(s_block["feature_csi"][f]["psi"]) for f in feats]
                fig_psi = go.Figure()
                fig_psi.add_bar(x=labels, y=base_psi, name=t("leg_2023_2024", lang), marker_color=theme["positive"])
                fig_psi.add_bar(x=labels, y=stress_psi, name=t("leg_stress", lang), marker_color=theme["danger"])
                fig_psi.add_hline(y=0.10, line_dash="dash", line_color=theme["warning"])
                fig_psi.add_hline(y=0.25, line_dash="dot", line_color=theme["danger"])
                fig_psi.update_layout(barmode="group", title=t("ch_psi_title", lang), yaxis_title="PSI / CSI")
                st.plotly_chart(style_plotly_fig(fig_psi, theme, height=340), use_container_width=True, config=PLOT_CONFIG)

            with gb:
                cal = gov["segment_calibration"]["driv_age_band"]
                fig_cal = go.Figure(
                    go.Bar(
                        x=[r["segment"] for r in cal],
                        y=[float(r["ae_ratio"]) for r in cal],
                        marker_color=[theme["positive"] if r["calibration_flag"] == "OK" else theme["warning"] for r in cal],
                        text=[f"{float(r['ae_ratio']):.2f}" for r in cal],
                        textposition="outside",
                        textfont={"family": "IBM Plex Mono, monospace", "color": theme["text"], "size": 11},
                    )
                )
                fig_cal.add_hline(y=1.0, line_color=theme["text"], line_width=1.4)
                fig_cal.add_hrect(y0=0.80, y1=1.20, fillcolor=theme["positive"], opacity=0.08, line_width=0)
                fig_cal.update_layout(title=t("ch_cal_title", lang), yaxis_title=t("ax_ae", lang))
                fig_cal.update_yaxes(range=[0, 1.45])
                st.plotly_chart(style_plotly_fig(fig_cal, theme, height=340), use_container_width=True, config=PLOT_CONFIG)

            st.markdown(f'<div class="ed-section">{t("sec_siu", lang)}</div>', unsafe_allow_html=True)
            siu_rows = [
                [
                    str(c["policy_id"]),
                    str(c["region_code"]),
                    str(c["driv_age"]),
                    str(c["bonus_malus"]),
                    str(c["claim_count"]),
                    f"€{float(c['claim_amount']):,.2f}",
                    f"€{float(c['pred_severity']):,.2f}",
                    f"{float(c['severity_ratio']):.2f}x",
                    str(c["triage_tier"]),
                ]
                for c in ft["top_cases"]
            ]
            st.markdown(
                render_data_table_html(
                    [
                        t("col_policy_id", lang),
                        t("col_region", lang),
                        t("col_age", lang),
                        t("col_bm", lang),
                        t("col_claims", lang),
                        t("col_actual_loss", lang),
                        t("col_pred_sev", lang),
                        t("col_ratio", lang),
                        t("col_tier", lang),
                    ],
                    siu_rows,
                    theme,
                    right_align_cols={0, 2, 3, 4, 5, 6, 7},
                    lang=lang,
                ),
                unsafe_allow_html=True,
            )

            st.markdown(f'<div class="ed-section">{t("sec_cal_audit", lang)}</div>', unsafe_allow_html=True)
            cal_rows = [
                [
                    str(r["segment"]),
                    f"{int(r['policy_count']):,}",
                    f"{float(r['exposure']):,.1f}",
                    f"€{float(r['actual_loss']):,.0f}",
                    f"€{float(r['predicted_loss']):,.0f}",
                    f"{float(r['ae_ratio']):.4f}",
                    str(r["calibration_flag"]),
                ]
                for r in gov["segment_calibration"]["driv_age_band"]
            ]
            st.markdown(
                render_data_table_html(
                    [
                        t("col_segment", lang),
                        t("col_policies", lang),
                        t("col_exposure", lang),
                        t("col_actual_loss", lang),
                        t("col_pred_loss", lang),
                        "A/E" if lang == "EN" else "G/B",
                        t("col_status", lang),
                    ],
                    cal_rows,
                    theme,
                    right_align_cols={1, 2, 3, 4, 5},
                    lang=lang,
                ),
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------------------
    # TAB 5: Model Validation (100% Native Interactive Plotly)
    # ------------------------------------------------------------------
    with tab_model:
        metrics_path = REPORTS_DIR / "model_metrics.json"
        if metrics_path.exists():
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
            st.markdown(f'<div class="ed-section">{t("sec_pp_comp", lang)}</div>', unsafe_allow_html=True)
            pp_rows = [
                [
                    name,
                    f"€{float(m['actual_total_claim']):,.0f}",
                    f"€{float(m['predicted_total_claim']):,.0f}",
                    f"{float(m['actual_to_expected_ratio']):.4f}",
                    f"{float(m['tweedie_deviance']):.4f}",
                    f"{float(m['normalized_gini']):.4f}",
                    f"€{float(m['mae']):,.2f}",
                ]
                for name, m in metrics["combined_pure_premium"].items()
            ]
            st.markdown(
                render_data_table_html(
                    [
                        t("col_model", lang),
                        t("col_actual_tot", lang),
                        t("col_pred_tot", lang),
                        "A/E" if lang == "EN" else "G/B",
                        t("col_tweedie_dev", lang),
                        t("col_norm_gini", lang),
                        "MAE",
                    ],
                    pp_rows,
                    theme,
                    right_align_cols={1, 2, 3, 4, 5, 6},
                    lang=lang,
                ),
                unsafe_allow_html=True,
            )

            # Row 1: Double-Lift & Lorenz/Gini
            m1a, m1b = st.columns(2)
            with m1a:
                dl = pd.DataFrame(metrics["double_lift_glm_vs_xgb"])
                fig_dl = go.Figure()
                fig_dl.add_trace(go.Scatter(x=dl["bucket"], y=dl["actual_pure_premium"], name=t("leg_actual", lang), mode="lines+markers", line={"color": theme["text"], "width": 2.3}))
                fig_dl.add_trace(go.Scatter(x=dl["bucket"], y=dl["xgb_pure_premium"], name="XGBoost", mode="lines+markers", line={"color": theme["primary"], "width": 2.0, "dash": "dash"}))
                fig_dl.add_trace(go.Scatter(x=dl["bucket"], y=dl["glm_pure_premium"], name="GLM", mode="lines+markers", line={"color": theme["secondary"], "width": 2.0, "dash": "dot"}))
                fig_dl.update_layout(title=t("ch_dl_title", lang), xaxis_title=t("ax_ratio_bucket", lang), yaxis_title=t("ax_pp_eur", lang))
                st.plotly_chart(style_plotly_fig(fig_dl, theme, height=345), use_container_width=True, config=PLOT_CONFIG)

            with m1b:
                fig_lor = go.Figure()
                fig_lor.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name=t("leg_random", lang), mode="lines", line={"color": theme["subtle"], "dash": "dot", "width": 1.3}))
                color_cycle = {"GLM Baseline": theme["secondary"], "XGBoost Two-Stage": theme["primary"], "XGBoost Tweedie": theme["accent"]}
                gini_lookup = {
                    "GLM Baseline": metrics["combined_pure_premium"]["GLM Baseline (Poisson x Gamma)"]["normalized_gini"],
                    "XGBoost Two-Stage": metrics["combined_pure_premium"]["XGBoost (Poisson x Gamma)"]["normalized_gini"],
                    "XGBoost Tweedie": metrics["combined_pure_premium"]["XGBoost Tweedie (p=1.5)"]["normalized_gini"],
                }
                for label, pts in metrics["lorenz_curves"].items():
                    fig_lor.add_trace(
                        go.Scatter(
                            x=[p["exposure_share"] for p in pts],
                            y=[p["loss_share"] for p in pts],
                            name=f"{label} ({gini_lookup.get(label, 0):.3f})",
                            mode="lines",
                            line={"color": color_cycle.get(label, theme["primary"]), "width": 2.2},
                        )
                    )
                fig_lor.update_layout(title=t("ch_lor_title", lang), xaxis_title=t("ax_cum_exp", lang), yaxis_title=t("ax_cum_loss", lang))
                st.plotly_chart(style_plotly_fig(fig_lor, theme, height=345), use_container_width=True, config=PLOT_CONFIG)

            # Row 2: Decile Lift & Interactive Global SHAP
            m2a, m2b = st.columns(2)
            with m2a:
                ld = pd.DataFrame(metrics["decile_lift_xgboost"])
                fig_lift = go.Figure()
                fig_lift.add_bar(x=[f"D{int(d)}" for d in ld["decile"]], y=ld["actual_pure_premium"], name=t("leg_actual_pp", lang), marker_color=theme["primary"])
                fig_lift.add_bar(x=[f"D{int(d)}" for d in ld["decile"]], y=ld["pred_pure_premium"], name=t("leg_pred_pp", lang), marker_color=theme["secondary"])
                fig_lift.update_layout(barmode="group", title=t("ch_lift_title", lang), xaxis_title=t("ax_decile", lang), yaxis_title=t("ax_pp_eur", lang))
                st.plotly_chart(style_plotly_fig(fig_lift, theme, height=345), use_container_width=True, config=PLOT_CONFIG)

            with m2b:
                shap_path = REPORTS_DIR / "shap_top_features.json"
                if shap_path.exists():
                    shap_data = json.loads(shap_path.read_text(encoding="utf-8"))
                    target_view = st.radio(
                        "Global SHAP model",
                        ["Frequency", "Severity"],
                        horizontal=True,
                        label_visibility="collapsed",
                        format_func=lambda v: t("shap_freq" if v == "Frequency" else "shap_sev", lang),
                    )
                    key = "frequency_top_features" if target_view == "Frequency" else "severity_top_features"
                    target_label = t("shap_freq" if target_view == "Frequency" else "shap_sev", lang)
                    s_df = pd.DataFrame(shap_data[key]).sort_values("mean_abs_shap", ascending=True)
                    fig_gs = go.Figure(
                        go.Bar(
                            x=s_df["mean_abs_shap"],
                            y=s_df["feature"],
                            orientation="h",
                            marker_color=theme["primary"] if target_view == "Frequency" else theme["secondary"],
                            text=[f"{float(v):.4f}" for v in s_df["mean_abs_shap"]],
                            textposition="outside",
                            textfont={"family": "IBM Plex Mono, monospace", "color": theme["text"], "size": 10},
                            cliponaxis=False,
                        )
                    )
                    max_s = float(s_df["mean_abs_shap"].max())
                    fig_gs.update_xaxes(range=[0, max_s * 1.25])
                    fig_gs.update_layout(title=t("ch_gs_title", lang, target=target_label), xaxis_title=t("ax_mean_shap", lang))
                    st.plotly_chart(
                        style_plotly_fig(fig_gs, theme, height=315, margin={"l": 16, "r": 34, "t": 42, "b": 38}),
                        use_container_width=True,
                        config=PLOT_CONFIG,
                    )

            # Component & CV Tables
            t_left, t_right = st.columns(2)
            with t_left:
                st.markdown(f'<div class="ed-section">{t("sec_freq_models", lang)}</div>', unsafe_allow_html=True)
                f_rows = [
                    [n, f"{m['poisson_deviance']:.5f}", f"{m['roc_auc']:.5f}", f"{m['pr_auc']:.5f}", f"{m['gini']:.5f}"]
                    for n, m in metrics["frequency_models"].items()
                ]
                st.markdown(
                    render_data_table_html([t("col_model", lang), t("col_poisson_dev", lang), "ROC-AUC", "PR-AUC", "Gini"], f_rows, theme, right_align_cols={1, 2, 3, 4}, lang=lang),
                    unsafe_allow_html=True,
                )
            with t_right:
                st.markdown(f'<div class="ed-section">{t("sec_sev_models", lang)}</div>', unsafe_allow_html=True)
                s_rows = [
                    [n, f"{m['gamma_deviance']:.5f}", f"€{m['mae']:,.2f}", f"€{m['rmse']:,.2f}"]
                    for n, m in metrics["severity_models"].items()
                ]
                st.markdown(
                    render_data_table_html([t("col_model", lang), t("col_gamma_dev", lang), "MAE", "RMSE"], s_rows, theme, right_align_cols={1, 2, 3}, lang=lang),
                    unsafe_allow_html=True,
                )

            if metrics.get("cv_stability"):
                st.markdown(f'<div class="ed-section">{t("sec_cv", lang)}</div>', unsafe_allow_html=True)
                cv_rows = [
                    [n, str(c["n_splits"]), f"{c['poisson_deviance_mean']:.5f} +/- {c['poisson_deviance_std']:.5f}", f"{c['roc_auc_mean']:.5f} +/- {c['roc_auc_std']:.5f}"]
                    for n, c in metrics["cv_stability"].items()
                ]
                st.markdown(
                    render_data_table_html([t("col_model", lang), t("col_folds", lang), t("col_poisson_full", lang), "ROC-AUC"], cv_rows, theme, right_align_cols={1, 2, 3}, lang=lang),
                    unsafe_allow_html=True,
                )


if __name__ == "__main__":
    main()
