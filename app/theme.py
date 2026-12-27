"""Akur8 x Sigortam.net inspired theme tokens, CSS, and HTML components (Light + Dark Mode)."""

from __future__ import annotations

from html import escape

LIGHT_THEME: dict[str, str] = {
    "name": "light",
    "canvas": "#F4F7FB",
    "card": "#FFFFFF",
    "card_alt": "#EEF4FA",
    "sidebar": "#FFFFFF",
    "border": "#DCE5F0",
    "text": "#0F172A",
    "muted": "#475569",
    "subtle": "#64748B",
    "primary": "#0077B6",
    "secondary": "#0089EC",
    "accent": "#FF7300",
    "teal": "#0EA5A4",
    "positive": "#059669",
    "warning": "#D97706",
    "danger": "#DC2626",
    "hero_bg": "linear-gradient(135deg, #0B192C 0%, #123458 55%, #0077B6 100%)",
    "hero_text": "#F8FAFC",
    "hero_muted": "#CBD5E1",
    "pill_bg": "rgba(255, 255, 255, 0.14)",
    "pill_border": "rgba(255, 255, 255, 0.25)",
    "shadow": "0 8px 24px rgba(15, 23, 42, 0.06)",
    "shadow_hover": "0 12px 30px rgba(0, 119, 182, 0.12)",
    "featured_bg": "linear-gradient(180deg, #F0F9FF 0%, #FFFFFF 38%)",
    "featured_border": "#0089EC",
    "grid_line": "rgba(15, 23, 42, 0.08)",
    "hover_bg": "#0F172A",
    "hover_text": "#F8FAFC",
    "tab_bg": "#E9F0F8",
}

DARK_THEME: dict[str, str] = {
    "name": "dark",
    "canvas": "#0B0E14",
    "card": "#131822",
    "card_alt": "#1A2232",
    "sidebar": "#0F141E",
    "border": "#263245",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "subtle": "#64748B",
    "primary": "#38BDF8",
    "secondary": "#818CF8",
    "accent": "#FB923C",
    "teal": "#2DD4BF",
    "positive": "#34D399",
    "warning": "#FBBF24",
    "danger": "#F87171",
    "hero_bg": "linear-gradient(135deg, #0D1424 0%, #162238 55%, #0C4A6E 100%)",
    "hero_text": "#F8FAFC",
    "hero_muted": "#CBD5E1",
    "pill_bg": "rgba(56, 189, 248, 0.14)",
    "pill_border": "rgba(56, 189, 248, 0.35)",
    "shadow": "0 10px 28px rgba(0, 0, 0, 0.38)",
    "shadow_hover": "0 14px 36px rgba(56, 189, 248, 0.16)",
    "featured_bg": "linear-gradient(180deg, #16263D 0%, #131822 45%)",
    "featured_border": "#38BDF8",
    "grid_line": "rgba(148, 163, 184, 0.14)",
    "hover_bg": "#1E293B",
    "hover_text": "#F8FAFC",
    "tab_bg": "#161D2A",
}


def get_theme(dark_mode: bool) -> dict[str, str]:
    return DARK_THEME if dark_mode else LIGHT_THEME


def build_theme_css(theme: dict[str, str]) -> str:
    """Return full theme-aware CSS overriding Streamlit surfaces, widgets, tabs & custom cards."""
    t = theme
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}}

.stApp, [data-testid="stAppViewContainer"] {{
    background-color: {t["canvas"]} !important;
    color: {t["text"]} !important;
}}

[data-testid="stHeader"] {{
    background-color: {t["canvas"]} !important;
    border-bottom: 1px solid {t["border"]};
}}
[data-testid="stHeader"] button,
[data-testid="stHeader"] a,
[data-testid="stHeader"] svg {{
    color: {t["muted"]} !important;
    fill: {t["muted"]} !important;
}}

[data-testid="stMainBlockContainer"],
.block-container {{
    width: 100% !important;
    max-width: 1380px !important;
    padding-top: 4.2rem !important;
    padding-left: 2.0rem !important;
    padding-right: 2.0rem !important;
    padding-bottom: 2.5rem !important;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: {t["sidebar"]} !important;
    border-right: 1px solid {t["border"]} !important;
}}
[data-testid="stSidebar"] * {{
    color: {t["text"]};
}}
[data-testid="stSidebar"] label p {{
    color: {t["muted"]} !important;
    font-weight: 500;
    font-size: 0.85rem;
}}

/* Typography */
h1, h2, h3, h4, p, span, label, li {{
    color: {t["text"]};
}}
[data-testid="stCaptionContainer"] p {{
    color: {t["muted"]} !important;
}}

/* Buttons */
[data-testid="stBaseButton-secondary"], .stButton > button {{
    background-color: {t["card_alt"]} !important;
    color: {t["text"]} !important;
    border: 1px solid {t["border"]} !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.74rem !important;
    padding: 0.32rem 0.35rem !important;
    white-space: nowrap !important;
    transition: all 0.18s ease !important;
}}
[data-testid="stBaseButton-secondary"]:hover, .stButton > button:hover {{
    border-color: {t["primary"]} !important;
    color: {t["primary"]} !important;
    transform: translateY(-1px);
}}

/* Inputs / Selectboxes / Dropdowns / Expanders */
[data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] div,
[data-testid="stMultiSelect"] [data-baseweb="select"],
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
[data-baseweb="select"],
[data-baseweb="select"] > div,
[data-baseweb="input"],
[data-baseweb="input"] > div,
[data-testid="stNumberInputContainer"],
[data-testid="stNumberInputContainer"] > div {{
    background-color: {t["card_alt"]} !important;
    border-color: {t["border"]} !important;
    color: {t["text"]} !important;
    border-radius: 10px !important;
}}
[data-testid="stSelectbox"] *,
[data-baseweb="select"] span,
[data-baseweb="select"] div,
[data-baseweb="input"] input,
[data-testid="stNumberInputContainer"] input {{
    color: {t["text"]} !important;
    -webkit-text-fill-color: {t["text"]} !important;
}}
[data-testid="stSelectbox"] [data-baseweb="select"] svg,
[data-baseweb="select"] svg,
[data-testid="stNumberInputContainer"] svg {{
    fill: {t["text"]} !important;
    color: {t["text"]} !important;
}}
[data-baseweb="popover"],
[role="listbox"] {{
    background-color: {t["card"]} !important;
    border: 1px solid {t["border"]} !important;
}}
[role="option"] {{
    background-color: {t["card"]} !important;
    color: {t["text"]} !important;
}}
[role="option"]:hover,
[role="option"][aria-selected="true"] {{
    background-color: {t["card_alt"]} !important;
    color: {t["primary"]} !important;
}}
[data-testid="stExpander"] {{
    background-color: {t["card"]} !important;
    border: 1px solid {t["border"]} !important;
    border-radius: 12px !important;
}}

/* Alert / Info boxes */
[data-testid="stAlert"],
[data-testid="stAlert"] > div,
[data-testid="stAlertContainer"] {{
    background-color: {t["card_alt"]} !important;
    color: {t["text"]} !important;
    border-radius: 12px !important;
}}
[data-testid="stAlert"] {{
    border: 1px solid {t["border"]} !important;
    border-left: 4px solid {t["primary"]} !important;
}}
[data-testid="stAlert"] p,
[data-testid="stAlert"] strong,
[data-testid="stAlert"] em {{
    color: {t["muted"]} !important;
    font-size: 0.87rem !important;
}}
[data-testid="stAlert"] code {{
    background-color: {t["card"]} !important;
    color: {t["primary"]} !important;
    border: 1px solid {t["border"]};
    border-radius: 5px;
    padding: 1px 5px;
}}

/* Themed HTML comparison table (razor-sharp in Light & Dark) */
.ins-table-wrap {{
    background: {t["card"]};
    border: 1px solid {t["border"]};
    border-radius: 14px;
    overflow: hidden;
    box-shadow: {t["shadow"]};
    margin-bottom: 12px;
}}
.ins-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.84rem;
    font-variant-numeric: tabular-nums;
}}
.ins-table thead th {{
    background: {t["card_alt"]};
    color: {t["muted"]} !important;
    font-weight: 700;
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    padding: 10px 14px;
    text-align: left;
    border-bottom: 1px solid {t["border"]};
}}
.ins-table thead th.num,
.ins-table tbody td.num {{
    text-align: right;
}}
.ins-table tbody td {{
    padding: 10px 14px;
    color: {t["text"]} !important;
    border-bottom: 1px solid {t["border"]};
}}
.ins-table tbody tr:last-child td {{
    border-bottom: none;
}}
.ins-table tbody td.accent {{
    color: {t["primary"]} !important;
    font-weight: 700;
}}

/* Modern Pill Tabs */
[data-testid="stTabs"] [role="tablist"] {{
    background-color: {t["tab_bg"]};
    padding: 6px;
    border-radius: 14px;
    border: 1px solid {t["border"]};
    gap: 6px;
    margin-bottom: 1.2rem;
    flex-wrap: wrap;
}}
[data-testid="stTabs"] [role="tab"] {{
    background: transparent !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 8px 14px !important;
    color: {t["muted"]} !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    transition: all 0.18s ease !important;
}}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{
    background-color: {t["card"]} !important;
    color: {t["primary"]} !important;
    box-shadow: {t["shadow"]} !important;
}}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{
    display: none !important;
}}

/* Sidebar Brand Card */
.ins-sidebar-brand {{
    background: {t["hero_bg"]};
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 12px;
    box-shadow: {t["shadow"]};
}}
.ins-sidebar-brand-title {{
    color: #F8FAFC !important;
    font-weight: 800;
    font-size: 1.02rem;
    letter-spacing: -0.02em;
    margin: 0;
}}
.ins-sidebar-brand-sub {{
    color: #CBD5E1 !important;
    font-size: 0.74rem;
    margin-top: 2px;
}}

/* Hero Banner (Akur8-inspired) */
.ins-hero {{
    background: {t["hero_bg"]};
    border-radius: 20px;
    padding: 28px 32px;
    margin-bottom: 16px;
    box-shadow: {t["shadow"]};
    border: 1px solid {t["pill_border"]};
    position: relative;
    overflow: hidden;
}}
.ins-hero-eyebrow {{
    display: inline-block;
    background: {t["pill_bg"]};
    border: 1px solid {t["pill_border"]};
    color: #E0F2FE !important;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 11px;
    border-radius: 999px;
    margin-bottom: 10px;
}}
.ins-hero-title {{
    color: {t["hero_text"]} !important;
    font-size: 2.0rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1.15;
    margin: 0 0 8px 0;
}}
.ins-hero-sub {{
    color: {t["hero_muted"]} !important;
    font-size: 0.96rem;
    line-height: 1.5;
    max-width: 820px;
    margin: 0 0 16px 0;
}}
.ins-pill-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}}
.ins-pill {{
    background: {t["pill_bg"]};
    border: 1px solid {t["pill_border"]};
    color: #F1F5F9 !important;
    font-size: 0.77rem;
    font-weight: 600;
    padding: 5px 12px;
    border-radius: 999px;
    font-variant-numeric: tabular-nums;
}}

/* Responsive KPI Grid (zero truncation) */
.ins-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
    gap: 14px;
    margin: 8px 0 18px 0;
}}
.ins-kpi-card {{
    background-color: {t["card"]};
    border: 1px solid {t["border"]};
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: {t["shadow"]};
    position: relative;
    overflow: hidden;
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}}
.ins-kpi-card:hover {{
    transform: translateY(-2px);
    box-shadow: {t["shadow_hover"]};
}}
.ins-kpi-accent {{
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
}}
.ins-kpi-label {{
    color: {t["muted"]} !important;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 8px;
}}
.ins-kpi-value {{
    color: {t["text"]} !important;
    font-size: 1.48rem;
    font-weight: 800;
    line-height: 1.15;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
    margin-bottom: 8px;
    word-break: break-word;
}}
.ins-kpi-delta {{
    display: inline-block;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 999px;
    font-variant-numeric: tabular-nums;
}}

/* 3-Column Quote Comparison Cards (Sigortam.net-inspired) */
.ins-quote-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(245px, 1fr));
    gap: 16px;
    margin: 10px 0 18px 0;
}}
.ins-quote-card {{
    background-color: {t["card"]};
    border: 1px solid {t["border"]};
    border-radius: 18px;
    padding: 20px 22px;
    box-shadow: {t["shadow"]};
    position: relative;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}}
.ins-quote-card:hover {{
    transform: translateY(-3px);
    box-shadow: {t["shadow_hover"]};
}}
.ins-quote-featured {{
    background: {t["featured_bg"]};
    border: 2px solid {t["featured_border"]};
}}
.ins-quote-badge {{
    display: inline-block;
    font-size: 0.70rem;
    font-weight: 800;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    padding: 4px 10px;
    border-radius: 999px;
    margin-bottom: 10px;
}}
.ins-quote-name {{
    font-size: 1.08rem;
    font-weight: 700;
    color: {t["text"]} !important;
    margin: 0 0 2px 0;
}}
.ins-quote-desc {{
    font-size: 0.79rem;
    color: {t["muted"]} !important;
    margin: 0 0 14px 0;
}}
.ins-quote-price {{
    font-size: 2.05rem;
    font-weight: 800;
    color: {t["text"]} !important;
    letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
    line-height: 1.1;
}}
.ins-quote-price-sub {{
    font-size: 0.78rem;
    color: {t["subtle"]} !important;
    margin-bottom: 14px;
}}
.ins-quote-list {{
    border-top: 1px solid {t["border"]};
    padding-top: 12px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    font-size: 0.82rem;
    color: {t["muted"]} !important;
    font-variant-numeric: tabular-nums;
}}
.ins-quote-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
}}
.ins-quote-row strong {{
    color: {t["text"]} !important;
    font-weight: 700;
}}

/* Section Title */
.ins-section-title {{
    font-size: 1.05rem;
    font-weight: 700;
    color: {t["text"]} !important;
    letter-spacing: -0.01em;
    margin: 10px 0 8px 0;
    display: flex;
    align-items: center;
    gap: 8px;
}}
</style>
"""


def render_hero_html(theme: dict[str, str], is_dark: bool, demo_mode: bool, policy_count_label: str) -> str:
    mode_label = "🌙 Dark Mode · Actuarial Terminal" if is_dark else "☀️ Light Mode · Executive Suite"
    data_pill = (
        f"🧪 Demo ({escape(policy_count_label)} Poliçe) + 678K Referans"
        if demo_mode
        else f"🗄️ {escape(policy_count_label)} freMTPL2 Poliçe"
    )
    return f"""
<div class="ins-hero">
  <div class="ins-hero-eyebrow">ACTUARIAL AI · MOTOR PRICING &amp; BI PLATFORM</div>
  <div class="ins-hero-title">🛡️ Insurance Pricing, Claim DW &amp; Executive BI</div>
  <div class="ins-hero-sub">
    Veri sızıntısız <strong>GLM, Random Forest, XGBoost &amp; Tweedie</strong> fiyatlandırma motoru,
    canlı <strong>SHAP XAI</strong> açıklamaları, <strong>What-If Tarife Simülatörü</strong> ve
    <strong>PSI Drift / SIU Fraud</strong> yönetişim paneli.
  </div>
  <div class="ins-pill-row">
    <span class="ins-pill">{data_pill}</span>
    <span class="ins-pill">📈 Norm. Gini 0.3490</span>
    <span class="ins-pill">🚀 7.21× Decile Lift</span>
    <span class="ins-pill">✅ PostgreSQL 16 CI</span>
    <span class="ins-pill">{mode_label}</span>
  </div>
</div>
"""


def render_kpi_grid_html(cards: list[dict], theme: dict[str, str]) -> str:
    """Render responsive KPI cards. Each card: label, value, delta, accent, tone ('pos'|'warn'|'neg'|'info')."""
    tone_colors = {
        "pos": (theme["positive"], "rgba(16, 185, 129, 0.14)"),
        "warn": (theme["warning"], "rgba(245, 158, 11, 0.15)"),
        "neg": (theme["danger"], "rgba(239, 68, 68, 0.15)"),
        "info": (theme["primary"], "rgba(56, 189, 248, 0.14)"),
    }
    html_cards = []
    for c in cards:
        accent = c.get("accent", theme["primary"])
        fg, bg = tone_colors.get(c.get("tone", "info"), tone_colors["info"])
        html_cards.append(
            f'<div class="ins-kpi-card">'
            f'<div class="ins-kpi-accent" style="background:{accent};"></div>'
            f'<div class="ins-kpi-label">{escape(str(c["label"]))}</div>'
            f'<div class="ins-kpi-value">{escape(str(c["value"]))}</div>'
            f'<div class="ins-kpi-delta" style="color:{fg};background:{bg};">{escape(str(c["delta"]))}</div>'
            f'</div>'
        )
    return f'<div class="ins-kpi-grid">{"".join(html_cards)}</div>'


def render_quote_cards_html(
    scored: dict,
    exposure: float,
    loading: float,
    theme: dict[str, str],
) -> str:
    """Render Sigortam.net-inspired 3-column quote comparison cards."""
    glm = scored["glm"]
    xgb = scored["xgboost"]
    tw = scored.get("xgboost_tweedie")

    tier = scored["risk_tier"]
    tier_color_map = {
        "Low Risk": (theme["positive"], "rgba(16, 185, 129, 0.16)"),
        "Moderate Risk": (theme["primary"], "rgba(56, 189, 248, 0.16)"),
        "Elevated Risk": (theme["warning"], "rgba(245, 158, 11, 0.18)"),
        "High Risk": (theme["danger"], "rgba(239, 68, 68, 0.18)"),
    }
    t_fg, t_bg = tier_color_map.get(tier, (theme["primary"], "rgba(56,189,248,0.16)"))

    glm_card = f"""
<div class="ins-quote-card">
  <div class="ins-quote-badge" style="color:{theme["muted"]};background:{theme["card_alt"]};">KLASİK REFERANS</div>
  <div class="ins-quote-name">GLM Baseline</div>
  <div class="ins-quote-desc">Poisson × Gamma · Şeffaf Aktüeryal Baz</div>
  <div class="ins-quote-price">€{glm["technical_quote"]:,.2f}</div>
  <div class="ins-quote-price-sub">Exp={exposure:.2f} · Gider/Kâr Yükü {loading * 100:.0f}%</div>
  <div class="ins-quote-list">
    <div class="ins-quote-row"><span>Yıllık Frekans</span><strong>{glm["frequency"] * 100:.2f}%</strong></div>
    <div class="ins-quote-row"><span>Hasar Olasılığı</span><strong>{glm["claim_probability"] * 100:.2f}%</strong></div>
    <div class="ins-quote-row"><span>Beklenen Şiddet</span><strong>€{glm["severity"]:,.0f}</strong></div>
    <div class="ins-quote-row"><span>Yıllık Saf Prim</span><strong>€{glm["pure_premium"]:,.2f}</strong></div>
  </div>
</div>
"""

    xgb_card = f"""
<div class="ins-quote-card ins-quote-featured">
  <div class="ins-quote-badge" style="color:#FFFFFF;background:{theme["accent"]};">⭐ ÖNERİLEN · EN YÜKSEK GINI</div>
  <div class="ins-quote-name">XGBoost 2-Aşamalı</div>
  <div class="ins-quote-desc">Poisson × Gamma · <span style="color:{t_fg};background:{t_bg};padding:2px 7px;border-radius:999px;font-weight:700;">{escape(tier)} ({scored["risk_index_vs_portfolio"]:.2f}×)</span></div>
  <div class="ins-quote-price" style="color:{theme["primary"]} !important;">€{xgb["technical_quote"]:,.2f}</div>
  <div class="ins-quote-price-sub">Exp={exposure:.2f} · Gider/Kâr Yükü {loading * 100:.0f}%</div>
  <div class="ins-quote-list">
    <div class="ins-quote-row"><span>Yıllık Frekans</span><strong>{xgb["frequency"] * 100:.2f}%</strong></div>
    <div class="ins-quote-row"><span>Hasar Olasılığı</span><strong>{xgb["claim_probability"] * 100:.2f}%</strong></div>
    <div class="ins-quote-row"><span>Beklenen Şiddet</span><strong>€{xgb["severity"]:,.0f}</strong></div>
    <div class="ins-quote-row"><span>Yıllık Saf Prim</span><strong>€{xgb["pure_premium"]:,.2f}</strong></div>
  </div>
</div>
"""

    if tw:
        tw_card = f"""
<div class="ins-quote-card">
  <div class="ins-quote-badge" style="color:{theme["secondary"]};background:{theme["card_alt"]};">TEK AŞAMALI ML</div>
  <div class="ins-quote-name">XGBoost Tweedie</div>
  <div class="ins-quote-desc">Tweedie (p=1.5) · Doğrudan Saf Prim</div>
  <div class="ins-quote-price">€{tw["technical_quote"]:,.2f}</div>
  <div class="ins-quote-price-sub">Exp={exposure:.2f} · Gider/Kâr Yükü {loading * 100:.0f}%</div>
  <div class="ins-quote-list">
    <div class="ins-quote-row"><span>Model Tipi</span><strong>Bileşik Tweedie</strong></div>
    <div class="ins-quote-row"><span>Beklenen Hasar</span><strong>€{tw["expected_loss"]:,.2f}</strong></div>
    <div class="ins-quote-row"><span>Yıllık Saf Prim</span><strong>€{tw["pure_premium"]:,.2f}</strong></div>
    <div class="ins-quote-row"><span>Gini (Ref. Test)</span><strong>0.3248</strong></div>
  </div>
</div>
"""
    else:
        tw_card = ""

    return f'<div class="ins-quote-grid">{glm_card}{xgb_card}{tw_card}</div>'


def render_comparison_table_html(rows: list[dict[str, str]]) -> str:
    """Render a crisp, theme-aware HTML comparison table for Light & Dark modes."""
    body_rows = "".join(
        f"<tr>"
        f"<td>{escape(r['metric'])}</td>"
        f"<td class='num accent'>{escape(r['xgb'])}</td>"
        f"<td class='num'>{escape(r['glm'])}</td>"
        f"</tr>"
        for r in rows
    )
    return (
        "<div class='ins-table-wrap'><table class='ins-table'>"
        "<thead><tr><th>Metrik</th><th class='num'>XGBoost</th><th class='num'>GLM</th></tr></thead>"
        f"<tbody>{body_rows}</tbody></table></div>"
    )


def style_plotly_fig(fig, theme: dict[str, str], height: int = 380):
    """Apply consistent Light/Dark actuarial styling to any Plotly figure."""
    fig.update_layout(
        paper_bgcolor=theme["card"],
        plot_bgcolor=theme["card"],
        font={"family": "Inter, sans-serif", "color": theme["text"], "size": 12},
        title_font={"family": "Inter, sans-serif", "color": theme["text"], "size": 14},
        height=height,
        hoverlabel={"bgcolor": theme["hover_bg"], "font_color": theme["hover_text"], "bordercolor": theme["border"]},
        legend={"font": {"color": theme["muted"]}, "bgcolor": "rgba(0,0,0,0)"},
        margin={"l": 20, "r": 42, "t": 46, "b": 46},
    )
    fig.update_xaxes(
        gridcolor=theme["grid_line"],
        zerolinecolor=theme["border"],
        tickfont={"color": theme["muted"]},
        title_font={"color": theme["muted"], "size": 12},
    )
    fig.update_yaxes(
        gridcolor=theme["grid_line"],
        zerolinecolor=theme["border"],
        tickfont={"color": theme["muted"]},
        title_font={"color": theme["muted"], "size": 12},
    )
    return fig
