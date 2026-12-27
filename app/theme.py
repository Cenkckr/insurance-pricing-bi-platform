"""Quiet-luxury fintech/actuarial design system (Light & Dark) with zero emojis."""

from __future__ import annotations

from html import escape

LIGHT_THEME: dict[str, str] = {
    "name": "light",
    "canvas": "#F8FAFC",
    "card": "#FFFFFF",
    "surface": "#F1F5F9",
    "sidebar": "#FFFFFF",
    "border": "#E2E8F0",
    "border_strong": "#CBD5E1",
    "text": "#0F172A",
    "muted": "#475569",
    "subtle": "#64748B",
    "primary": "#1D4ED8",
    "secondary": "#4F46E5",
    "accent": "#0F766E",
    "positive": "#047857",
    "positive_bg": "rgba(4, 120, 87, 0.09)",
    "warning": "#B45309",
    "warning_bg": "rgba(180, 83, 9, 0.10)",
    "danger": "#B91C1C",
    "danger_bg": "rgba(185, 28, 28, 0.09)",
    "info_bg": "rgba(29, 78, 216, 0.08)",
    "grid_line": "rgba(15, 23, 42, 0.07)",
    "hover_bg": "#0F172A",
    "hover_text": "#F8FAFC",
    "shadow": "0 1px 2px rgba(15, 23, 42, 0.04)",
    "color_scheme": "light",
    "logo_bg": "#0F172A",
    "logo_fg": "#F8FAFC",
}

DARK_THEME: dict[str, str] = {
    "name": "dark",
    "canvas": "#090D16",
    "card": "#111827",
    "surface": "#1A2233",
    "sidebar": "#0D121D",
    "border": "#1F2937",
    "border_strong": "#334155",
    "text": "#F3F4F6",
    "muted": "#9CA3AF",
    "subtle": "#6B7280",
    "primary": "#60A5FA",
    "secondary": "#818CF8",
    "accent": "#2DD4BF",
    "positive": "#34D399",
    "positive_bg": "rgba(52, 211, 153, 0.12)",
    "warning": "#FBBF24",
    "warning_bg": "rgba(251, 191, 36, 0.12)",
    "danger": "#F87171",
    "danger_bg": "rgba(248, 113, 113, 0.13)",
    "info_bg": "rgba(96, 165, 250, 0.13)",
    "grid_line": "rgba(148, 163, 184, 0.11)",
    "hover_bg": "#1F2937",
    "hover_text": "#F9FAFB",
    "shadow": "0 1px 3px rgba(0, 0, 0, 0.45)",
    "color_scheme": "dark",
    "logo_bg": "#1E293B",
    "logo_fg": "#60A5FA",
}

STATUS_TONES: dict[str, str] = {
    "Stable": "pos",
    "OK": "pos",
    "Low Risk": "pos",
    "Moderate Shift": "warn",
    "Moderate Risk": "info",
    "Elevated Risk": "warn",
    "Review": "warn",
    "Significant Drift": "neg",
    "High Risk": "neg",
    "High Priority (SIU)": "neg",
    "Medium Priority": "warn",
}


def get_theme(dark_mode: bool) -> dict[str, str]:
    return DARK_THEME if dark_mode else LIGHT_THEME


def build_theme_css(theme: dict[str, str]) -> str:
    """Return restrained editorial CSS with bulletproof Light & Dark widget support."""
    t = theme
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {{
    color-scheme: {t["color_scheme"]};
    --background-color: {t["canvas"]};
    --secondary-background-color: {t["card"]};
    --text-color: {t["text"]};
    --primary-color: {t["primary"]};
}}

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    -webkit-font-smoothing: antialiased;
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
    color: {t["subtle"]} !important;
    fill: {t["subtle"]} !important;
}}

[data-testid="stMainBlockContainer"],
.block-container {{
    width: 100% !important;
    max-width: 1380px !important;
    padding: 4.1rem 2.0rem 3.0rem 2.0rem !important;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: {t["sidebar"]} !important;
    border-right: 1px solid {t["border"]} !important;
}}
[data-testid="stSidebar"] label p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
    color: {t["muted"]} !important;
    font-size: 0.81rem !important;
    font-weight: 500;
}}
[data-testid="stSidebar"] hr {{
    border-color: {t["border"]} !important;
    margin: 0.85rem 0 !important;
}}

/* Clean Typography */
h1, h2, h3, h4 {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    color: {t["text"]} !important;
    letter-spacing: -0.02em;
}}
p, span, label, li {{
    color: {t["text"]};
}}
[data-testid="stCaptionContainer"] p {{
    color: {t["subtle"]} !important;
    font-size: 0.78rem !important;
}}

/* Quiet Buttons */
[data-testid="stBaseButton-secondary"], .stButton > button {{
    background-color: {t["surface"]} !important;
    color: {t["text"]} !important;
    border: 1px solid {t["border"]} !important;
    border-radius: 7px !important;
    font-weight: 500 !important;
    font-size: 0.75rem !important;
    padding: 0.30rem 0.40rem !important;
    white-space: nowrap !important;
    box-shadow: none !important;
    transition: border-color 0.15s ease, color 0.15s ease, background-color 0.15s ease !important;
}}
[data-testid="stBaseButton-secondary"]:hover, .stButton > button:hover {{
    border-color: {t["primary"]} !important;
    color: {t["primary"]} !important;
    background-color: {t["info_bg"]} !important;
}}

/* Bulletproof Dark & Light Native Inputs / Selectboxes / Dropdowns */
[data-testid="stSelectbox"] div,
[data-testid="stMultiSelect"] div,
[data-baseweb="select"],
[data-baseweb="select"] div,
[data-baseweb="input"],
[data-baseweb="input"] > div,
[data-baseweb="base-input"],
[data-testid="stNumberInputContainer"],
[data-testid="stNumberInputContainer"] > div {{
    background-color: {t["surface"]} !important;
    background: {t["surface"]} !important;
    border-color: {t["border"]} !important;
    color: {t["text"]} !important;
}}
[data-testid="stSelectbox"] div[data-baseweb="select"],
[data-testid="stMultiSelect"] div[data-baseweb="select"],
[data-testid="stNumberInputContainer"] {{
    border: 1px solid {t["border"]} !important;
    border-radius: 7px !important;
}}
[data-testid="stSelectbox"] span,
[data-testid="stSelectbox"] input,
[data-testid="stSelectbox"] p,
[data-testid="stMultiSelect"] input,
[data-baseweb="select"] *,
[data-baseweb="input"] input,
[data-testid="stNumberInputContainer"] input {{
    color: {t["text"]} !important;
    -webkit-text-fill-color: {t["text"]} !important;
    caret-color: {t["text"]} !important;
}}
[data-testid="stSelectbox"] svg,
[data-testid="stMultiSelect"] svg,
[data-testid="stNumberInputContainer"] svg {{
    fill: {t["muted"]} !important;
    color: {t["muted"]} !important;
}}
[data-baseweb="popover"],
[data-baseweb="menu"],
[role="listbox"] {{
    background-color: {t["card"]} !important;
    border: 1px solid {t["border_strong"]} !important;
}}
[role="option"] {{
    background-color: {t["card"]} !important;
    color: {t["text"]} !important;
    font-size: 0.84rem !important;
}}
[role="option"]:hover,
[role="option"][aria-selected="true"] {{
    background-color: {t["surface"]} !important;
    color: {t["primary"]} !important;
}}
[data-testid="stMultiSelect"] span[data-baseweb="tag"] {{
    background-color: {t["info_bg"]} !important;
    border: 1px solid {t["primary"]} !important;
    color: {t["primary"]} !important;
}}
[data-testid="stMultiSelect"] span[data-baseweb="tag"] span {{
    color: {t["text"]} !important;
    -webkit-text-fill-color: {t["text"]} !important;
}}
[data-testid="stExpander"] {{
    background-color: {t["card"]} !important;
    border: 1px solid {t["border"]} !important;
    border-radius: 8px !important;
}}
[data-testid="stRadio"] label p {{
    color: {t["text"]} !important;
    font-size: 0.83rem !important;
}}

/* Underline Enterprise Tabs (Stripe / Linear style) */
[data-testid="stTabs"] [role="tablist"] {{
    background: transparent !important;
    border-bottom: 1px solid {t["border"]} !important;
    gap: 4px;
    padding: 0 !important;
    margin-bottom: 1.15rem;
    flex-wrap: wrap;
}}
[data-testid="stTabs"] [role="tab"] {{
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    padding: 10px 14px !important;
    color: {t["subtle"]} !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
    letter-spacing: -0.01em;
    transition: color 0.15s ease, border-color 0.15s ease !important;
}}
[data-testid="stTabs"] [role="tab"]:hover {{
    color: {t["text"]} !important;
}}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{
    color: {t["primary"]} !important;
    font-weight: 600 !important;
    border-bottom: 2px solid {t["primary"]} !important;
}}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{
    display: none !important;
}}

/* Editorial Brand & Header */
.ed-sidebar-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 2px 12px 2px;
    border-bottom: 1px solid {t["border"]};
    margin-bottom: 12px;
}}
.ed-logo {{
    width: 30px;
    height: 30px;
    border-radius: 7px;
    background: {t["logo_bg"]};
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}
.ed-brand-name {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.90rem;
    font-weight: 700;
    color: {t["text"]} !important;
    line-height: 1.15;
    letter-spacing: -0.02em;
}}
.ed-brand-sub {{
    font-size: 0.70rem;
    color: {t["subtle"]} !important;
    font-weight: 500;
}}

.ed-header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 12px;
    padding: 0 0 14px 0;
    border-bottom: 1px solid {t["border"]};
    margin-bottom: 10px;
}}
.ed-header-eyebrow {{
    font-size: 0.70rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {t["primary"]} !important;
    margin-bottom: 4px;
}}
.ed-header-title {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    font-size: 1.62rem;
    font-weight: 700;
    color: {t["text"]} !important;
    letter-spacing: -0.03em;
    line-height: 1.18;
    margin: 0;
}}
.ed-header-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
}}
.ed-meta-chip {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 500;
    color: {t["muted"]} !important;
    background: {t["card"]};
    border: 1px solid {t["border"]};
    padding: 4px 10px;
    border-radius: 6px;
}}
.ed-dot {{
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: {t["positive"]};
    margin-right: 6px;
    vertical-align: middle;
}}
.ed-disclosure {{
    font-size: 0.78rem;
    color: {t["subtle"]} !important;
    margin: 0 0 14px 0;
    line-height: 1.45;
}}
.ed-disclosure strong {{
    color: {t["muted"]} !important;
    font-weight: 600;
}}
.ed-disclosure code {{
    background-color: {t["surface"]} !important;
    color: {t["primary"]} !important;
    border: 1px solid {t["border"]} !important;
    border-radius: 4px;
    padding: 1px 5px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
}}

/* Section Headers */
.ed-section {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    font-size: 0.94rem;
    font-weight: 700;
    color: {t["text"]} !important;
    letter-spacing: -0.01em;
    margin: 14px 0 8px 0;
}}
.ed-section-sub {{
    font-size: 0.77rem;
    color: {t["subtle"]} !important;
    margin: -4px 0 10px 0;
}}

/* Minimalist KPI Grid */
.ed-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px;
    margin: 6px 0 18px 0;
}}
.ed-kpi-card {{
    background: {t["card"]};
    border: 1px solid {t["border"]};
    border-radius: 10px;
    padding: 15px 16px;
    box-shadow: {t["shadow"]};
}}
.ed-kpi-label {{
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: {t["subtle"]} !important;
    margin-bottom: 8px;
}}
.ed-kpi-value {{
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.38rem;
    font-weight: 700;
    color: {t["text"]} !important;
    letter-spacing: -0.02em;
    line-height: 1.15;
    margin-bottom: 8px;
}}
.ed-kpi-delta {{
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.70rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
}}

/* 3-Column Quote Comparison Cards */
.ed-quote-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(215px, 1fr));
    gap: 14px;
    margin: 6px 0 18px 0;
}}
.ed-quote-card {{
    background: {t["card"]};
    border: 1px solid {t["border"]};
    border-radius: 10px;
    padding: 18px 20px;
    box-shadow: {t["shadow"]};
}}
.ed-quote-card-featured {{
    border: 1.5px solid {t["primary"]};
    background: {t["card"]};
}}
.ed-quote-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
}}
.ed-quote-kicker {{
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: {t["subtle"]} !important;
}}
.ed-pill {{
    font-size: 0.66rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    letter-spacing: 0.02em;
}}
.ed-quote-name {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.98rem;
    font-weight: 700;
    color: {t["text"]} !important;
    margin: 0 0 2px 0;
}}
.ed-quote-desc {{
    font-size: 0.76rem;
    color: {t["subtle"]} !important;
    margin: 0 0 12px 0;
}}
.ed-quote-price {{
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.78rem;
    font-weight: 700;
    color: {t["text"]} !important;
    letter-spacing: -0.03em;
    line-height: 1.1;
}}
.ed-quote-sub {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.71rem;
    color: {t["subtle"]} !important;
    margin: 4px 0 12px 0;
}}
.ed-quote-rows {{
    border-top: 1px solid {t["border"]};
    padding-top: 10px;
    display: flex;
    flex-direction: column;
    gap: 5px;
    font-size: 0.79rem;
}}
.ed-quote-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: {t["muted"]} !important;
}}
.ed-quote-row strong {{
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.79rem;
    font-weight: 600;
    color: {t["text"]} !important;
}}

/* Bespoke Data Table */
.ed-table-wrap {{
    background: {t["card"]};
    border: 1px solid {t["border"]};
    border-radius: 10px;
    overflow-x: auto;
    box-shadow: {t["shadow"]};
    margin-bottom: 14px;
}}
.ed-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.80rem;
}}
.ed-table thead th {{
    background: {t["surface"]};
    color: {t["muted"]} !important;
    font-weight: 600;
    font-size: 0.69rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 9px 12px;
    text-align: left;
    border-bottom: 1px solid {t["border"]};
    white-space: nowrap;
}}
.ed-table thead th.num,
.ed-table tbody td.num {{
    text-align: right;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
}}
.ed-table tbody td {{
    padding: 9px 12px;
    color: {t["text"]} !important;
    border-bottom: 1px solid {t["border"]};
    white-space: nowrap;
}}
.ed-table tbody tr:last-child td {{
    border-bottom: none;
}}
.ed-table tbody tr:hover td {{
    background: {t["surface"]};
}}
.ed-badge {{
    display: inline-block;
    font-size: 0.69rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
}}
</style>
"""


def _tone_pair(tone: str, theme: dict[str, str]) -> tuple[str, str]:
    mapping = {
        "pos": (theme["positive"], theme["positive_bg"]),
        "warn": (theme["warning"], theme["warning_bg"]),
        "neg": (theme["danger"], theme["danger_bg"]),
        "info": (theme["primary"], theme["info_bg"]),
    }
    return mapping.get(tone, mapping["info"])


def render_sidebar_brand_html(theme: dict[str, str]) -> str:
    svg = (
        f'<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M8 1.5L13.5 4V8.2C13.5 11.4 11.1 13.7 8 14.7C4.9 13.7 2.5 11.4 2.5 8.2V4L8 1.5Z" '
        f'stroke="{theme["logo_fg"]}" stroke-width="1.5" stroke-linejoin="round"/>'
        f'<path d="M5.5 9.2L7.3 7.4L9 9.1L11.2 6.2" stroke="{theme["logo_fg"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
        f"</svg>"
    )
    return (
        f'<div class="ed-sidebar-brand">'
        f'<div class="ed-logo">{svg}</div>'
        f"<div>"
        f'<div class="ed-brand-name">Actuarial Pricing</div>'
        f'<div class="ed-brand-sub">freMTPL2 Risk Workbench</div>'
        f"</div></div>"
    )


def render_header_html(theme: dict[str, str], is_dark: bool, demo_mode: bool, policy_count_label: str) -> str:
    mode_chip = "Dark Workspace" if is_dark else "Light Workspace"
    data_chip = f"Demo: {escape(policy_count_label)} policies" if demo_mode else f"{escape(policy_count_label)} freMTPL2"
    disclosure = (
        f"<strong>Methodology note:</strong> Live scoring, SQL views and simulator run on an isolated "
        f"<code>{escape(policy_count_label)}</code>-policy synthetic workspace; validation, governance and BI metrics "
        f"reflect the full <code>678,013</code>-policy real <code>freMTPL2</code> run. "
        f"<code>estimated_premium</code> and <code>policy_date</code> are deterministic derived fields."
        if demo_mode
        else (
            "<strong>Methodology note:</strong> Raw <code>freMTPL2</code> omits insurer tariff premiums and policy dates; "
            "<code>estimated_premium</code> and <code>policy_date</code> (2023-2024) are deterministic derived enrichments."
        )
    )
    return f"""
<div class="ed-header">
  <div>
    <div class="ed-header-eyebrow">Motor Insurance Pricing &amp; Governance</div>
    <div class="ed-header-title">Insurance Pricing &amp; Risk Intelligence</div>
  </div>
  <div class="ed-header-meta">
    <span class="ed-meta-chip"><span class="ed-dot"></span>{data_chip}</span>
    <span class="ed-meta-chip">Norm. Gini 0.3490</span>
    <span class="ed-meta-chip">{mode_chip}</span>
  </div>
</div>
<div class="ed-disclosure">{disclosure}</div>
"""


def render_kpi_grid_html(cards: list[dict], theme: dict[str, str]) -> str:
    html_cards = []
    for c in cards:
        fg, bg = _tone_pair(c.get("tone", "info"), theme)
        html_cards.append(
            f'<div class="ed-kpi-card">'
            f'<div class="ed-kpi-label">{escape(str(c["label"]))}</div>'
            f'<div class="ed-kpi-value">{escape(str(c["value"]))}</div>'
            f'<div class="ed-kpi-delta" style="color:{fg};background:{bg};">{escape(str(c["delta"]))}</div>'
            f"</div>"
        )
    return f'<div class="ed-kpi-grid">{"".join(html_cards)}</div>'


def render_quote_cards_html(
    scored: dict,
    exposure: float,
    loading: float,
    theme: dict[str, str],
) -> str:
    glm = scored["glm"]
    xgb = scored["xgboost"]
    tw = scored.get("xgboost_tweedie")

    tier = scored["risk_tier"]
    t_fg, t_bg = _tone_pair(STATUS_TONES.get(tier, "info"), theme)

    glm_card = f"""
<div class="ed-quote-card">
  <div class="ed-quote-top">
    <span class="ed-quote-kicker">Baseline</span>
    <span class="ed-pill" style="color:{theme["muted"]};background:{theme["surface"]};">Regulatory GLM</span>
  </div>
  <div class="ed-quote-name">GLM Two-Stage</div>
  <div class="ed-quote-desc">Poisson frequency x Gamma severity</div>
  <div class="ed-quote-price">€{glm["technical_quote"]:,.2f}</div>
  <div class="ed-quote-sub">Exp {exposure:.2f} | Loading {loading * 100:.0f}%</div>
  <div class="ed-quote-rows">
    <div class="ed-quote-row"><span>Annual Frequency</span><strong>{glm["frequency"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>Claim Probability</span><strong>{glm["claim_probability"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>Expected Severity</span><strong>€{glm["severity"]:,.0f}</strong></div>
    <div class="ed-quote-row"><span>Annual Pure Premium</span><strong>€{glm["pure_premium"]:,.2f}</strong></div>
  </div>
</div>
"""

    xgb_card = f"""
<div class="ed-quote-card ed-quote-card-featured">
  <div class="ed-quote-top">
    <span class="ed-quote-kicker" style="color:{theme["primary"]} !important;">Recommended</span>
    <span class="ed-pill" style="color:{t_fg};background:{t_bg};">{escape(tier)} · {scored["risk_index_vs_portfolio"]:.2f}x</span>
  </div>
  <div class="ed-quote-name">XGBoost Two-Stage</div>
  <div class="ed-quote-desc">Poisson x Gamma | Best test Gini (0.3490)</div>
  <div class="ed-quote-price" style="color:{theme["primary"]} !important;">€{xgb["technical_quote"]:,.2f}</div>
  <div class="ed-quote-sub">Exp {exposure:.2f} | Loading {loading * 100:.0f}%</div>
  <div class="ed-quote-rows">
    <div class="ed-quote-row"><span>Annual Frequency</span><strong>{xgb["frequency"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>Claim Probability</span><strong>{xgb["claim_probability"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>Expected Severity</span><strong>€{xgb["severity"]:,.0f}</strong></div>
    <div class="ed-quote-row"><span>Annual Pure Premium</span><strong>€{xgb["pure_premium"]:,.2f}</strong></div>
  </div>
</div>
"""

    if tw:
        tw_card = f"""
<div class="ed-quote-card">
  <div class="ed-quote-top">
    <span class="ed-quote-kicker">Single-Stage</span>
    <span class="ed-pill" style="color:{theme["secondary"]};background:{theme["info_bg"]};">Tweedie p=1.5</span>
  </div>
  <div class="ed-quote-name">XGBoost Tweedie</div>
  <div class="ed-quote-desc">Direct compound pure-premium model</div>
  <div class="ed-quote-price">€{tw["technical_quote"]:,.2f}</div>
  <div class="ed-quote-sub">Exp {exposure:.2f} | Loading {loading * 100:.0f}%</div>
  <div class="ed-quote-rows">
    <div class="ed-quote-row"><span>Model Structure</span><strong>Direct Tweedie</strong></div>
    <div class="ed-quote-row"><span>Expected Loss</span><strong>€{tw["expected_loss"]:,.2f}</strong></div>
    <div class="ed-quote-row"><span>Annual Pure Premium</span><strong>€{tw["pure_premium"]:,.2f}</strong></div>
    <div class="ed-quote-row"><span>Ref. Test Gini</span><strong>0.3248</strong></div>
  </div>
</div>
"""
    else:
        tw_card = ""

    return f'<div class="ed-quote-grid">{glm_card}{xgb_card}{tw_card}</div>'


def render_data_table_html(
    headers: list[str],
    rows: list[list[str]],
    theme: dict[str, str],
    right_align_cols: set[int] | None = None,
) -> str:
    """Render a crisp, theme-aware HTML table with optional status badge detection."""
    right_cols = right_align_cols or set()
    head_cells = "".join(
        f'<th class="{"num" if i in right_cols else ""}">{escape(h)}</th>'
        for i, h in enumerate(headers)
    )
    body_rows = []
    for row in rows:
        tds = []
        for i, raw_val in enumerate(row):
            val = str(raw_val)
            if val in STATUS_TONES:
                fg, bg = _tone_pair(STATUS_TONES[val], theme)
                content = f'<span class="ed-badge" style="color:{fg};background:{bg};">{escape(val)}</span>'
            else:
                content = escape(val)
            tds.append(f'<td class="{"num" if i in right_cols else ""}">{content}</td>')
        body_rows.append(f"<tr>{''.join(tds)}</tr>")
    return (
        f'<div class="ed-table-wrap"><table class="ed-table">'
        f"<thead><tr>{head_cells}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody></table></div>"
    )


def style_plotly_fig(fig, theme: dict[str, str], height: int = 360, margin: dict | None = None):
    """Apply consistent quiet-luxury Light/Dark styling to Plotly figures."""
    fig.update_layout(
        paper_bgcolor=theme["card"],
        plot_bgcolor=theme["card"],
        font={"family": "Inter, sans-serif", "color": theme["text"], "size": 11.5},
        title_font={"family": "Plus Jakarta Sans, sans-serif", "color": theme["text"], "size": 13.5},
        height=height,
        hoverlabel={"bgcolor": theme["hover_bg"], "font_color": theme["hover_text"], "bordercolor": theme["border_strong"]},
        legend={"font": {"color": theme["muted"], "size": 11}, "bgcolor": "rgba(0,0,0,0)"},
        margin=margin or {"l": 24, "r": 24, "t": 44, "b": 38},
    )
    fig.update_xaxes(
        gridcolor=theme["grid_line"],
        zerolinecolor=theme["border_strong"],
        tickfont={"color": theme["muted"], "size": 10.5},
        title_font={"color": theme["muted"], "size": 11},
    )
    fig.update_yaxes(
        gridcolor=theme["grid_line"],
        zerolinecolor=theme["border_strong"],
        tickfont={"color": theme["muted"], "size": 10.5},
        title_font={"color": theme["muted"], "size": 11},
    )
    return fig
