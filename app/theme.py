"""Aurelia Assurance (Est. 1924 · Zurich) heritage design system (Light & Dark)."""

from __future__ import annotations

from html import escape

from app.i18n import normalize_lang, t, translate_status

LIGHT_THEME: dict[str, str] = {
    "name": "light",
    "canvas": "#F6F4EE",
    "card": "#FFFDF9",
    "surface": "#EDE9DF",
    "sidebar": "#F1EFE8",
    "border": "#DED9CC",
    "border_strong": "#C5BEB0",
    "text": "#141D1A",
    "muted": "#44524D",
    "subtle": "#6B7873",
    "primary": "#0E4D3B",
    "secondary": "#9A6B2F",
    "accent": "#1E5B6B",
    "positive": "#156A4E",
    "positive_bg": "rgba(21, 106, 78, 0.10)",
    "warning": "#A6631B",
    "warning_bg": "rgba(166, 99, 27, 0.11)",
    "danger": "#A82A2A",
    "danger_bg": "rgba(168, 42, 42, 0.10)",
    "info_bg": "rgba(14, 77, 59, 0.09)",
    "brass_bg": "rgba(154, 107, 47, 0.12)",
    "grid_line": "rgba(20, 29, 26, 0.08)",
    "hover_bg": "#141D1A",
    "hover_text": "#F6F4EE",
    "shadow": "0 1px 3px rgba(20, 29, 26, 0.05)",
    "color_scheme": "light",
    "logo_bg": "#0E4D3B",
    "logo_fg": "#F6F4EE",
    "logo_accent": "#D4A359",
}

DARK_THEME: dict[str, str] = {
    "name": "dark",
    "canvas": "#0A110F",
    "card": "#111B18",
    "surface": "#182521",
    "sidebar": "#0D1613",
    "border": "#22332D",
    "border_strong": "#324A42",
    "text": "#F2EFE9",
    "muted": "#A7B5AF",
    "subtle": "#7D8F88",
    "primary": "#34B38A",
    "secondary": "#D4A359",
    "accent": "#58B8C9",
    "positive": "#4ADE9B",
    "positive_bg": "rgba(74, 222, 155, 0.12)",
    "warning": "#EAB354",
    "warning_bg": "rgba(234, 179, 84, 0.13)",
    "danger": "#F07171",
    "danger_bg": "rgba(240, 113, 113, 0.13)",
    "info_bg": "rgba(52, 179, 138, 0.13)",
    "brass_bg": "rgba(212, 163, 89, 0.14)",
    "grid_line": "rgba(242, 239, 233, 0.09)",
    "hover_bg": "#182521",
    "hover_text": "#F2EFE9",
    "shadow": "0 2px 6px rgba(0, 0, 0, 0.45)",
    "color_scheme": "dark",
    "logo_bg": "#142620",
    "logo_fg": "#F2EFE9",
    "logo_accent": "#D4A359",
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
    """Return Aurelia Assurance heritage editorial CSS with Light & Dark widget support."""
    t_map = theme
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700&family=Fraunces:ital,opsz,wght@0,9..144,500;0,9..144,600;0,9..144,700;1,9..144,500&family=IBM+Plex+Mono:wght@400;500;600;700&display=swap');

:root {{
    color-scheme: {t_map["color_scheme"]};
    --background-color: {t_map["canvas"]};
    --secondary-background-color: {t_map["card"]};
    --text-color: {t_map["text"]};
    --primary-color: {t_map["primary"]};
}}

html, body, [class*="css"] {{
    font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    -webkit-font-smoothing: antialiased;
}}

.stApp, [data-testid="stAppViewContainer"] {{
    background-color: {t_map["canvas"]} !important;
    color: {t_map["text"]} !important;
}}

[data-testid="stHeader"] {{
    background-color: {t_map["canvas"]} !important;
    border-bottom: 1px solid {t_map["border"]};
}}
[data-testid="stHeader"] button,
[data-testid="stHeader"] a,
[data-testid="stHeader"] svg {{
    color: {t_map["subtle"]} !important;
    fill: {t_map["subtle"]} !important;
}}

[data-testid="stMainBlockContainer"],
.block-container {{
    width: 100% !important;
    max-width: 1380px !important;
    padding: 3.6rem 2.0rem 3.0rem 2.0rem !important;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: {t_map["sidebar"]} !important;
    border-right: 1px solid {t_map["border"]} !important;
}}
[data-testid="stSidebar"] label p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
    color: {t_map["muted"]} !important;
    font-size: 0.81rem !important;
    font-weight: 500;
}}
[data-testid="stSidebar"] hr {{
    border-color: {t_map["border"]} !important;
    margin: 0.85rem 0 !important;
}}

/* Heritage Editorial Typography */
h1, h2, h3, h4 {{
    font-family: 'Fraunces', Georgia, serif !important;
    color: {t_map["text"]} !important;
    letter-spacing: -0.02em;
}}
p, span, label, li {{
    color: {t_map["text"]};
}}
[data-testid="stCaptionContainer"] p {{
    color: {t_map["subtle"]} !important;
    font-size: 0.78rem !important;
}}

/* Top Utility Bar & Language Switcher (st.segmented_control) */
.au-topbar-strip {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.67rem;
    font-weight: 500;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: {t_map["secondary"]} !important;
    padding: 4px 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}
.au-topbar-dot {{
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 1px;
    transform: rotate(45deg);
    background: {t_map["secondary"]};
    margin-right: 8px;
    vertical-align: middle;
}}
[data-testid="stButtonGroup"] {{
    display: flex;
    justify-content: flex-end;
}}
[data-testid="stButtonGroup"] [role="radiogroup"],
[data-testid="stButtonGroup"] div {{
    gap: 2px;
}}
[data-testid="stButtonGroup"] button {{
    background-color: {t_map["surface"]} !important;
    border: 1px solid {t_map["border_strong"]} !important;
    color: {t_map["muted"]} !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.71rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.06em !important;
    padding: 0.22rem 0.68rem !important;
    min-height: 1.85rem !important;
    border-radius: 6px !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease !important;
}}
[data-testid="stButtonGroup"] button p {{
    color: inherit !important;
    -webkit-text-fill-color: inherit !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.71rem !important;
    font-weight: 600 !important;
}}
[data-testid="stButtonGroup"] button:hover {{
    border-color: {t_map["primary"]} !important;
    color: {t_map["primary"]} !important;
}}
[data-testid="stButtonGroup"] button[aria-checked="true"],
[data-testid="stButtonGroup"] button[aria-pressed="true"],
[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] {{
    background-color: {t_map["primary"]} !important;
    border-color: {t_map["primary"]} !important;
    color: {t_map["logo_fg"]} !important;
}}
[data-testid="stButtonGroup"] button[aria-checked="true"] p,
[data-testid="stButtonGroup"] button[aria-pressed="true"] p,
[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] p {{
    color: {t_map["logo_fg"]} !important;
    -webkit-text-fill-color: {t_map["logo_fg"]} !important;
}}

/* Quiet Buttons */
[data-testid="stBaseButton-secondary"], .stButton > button {{
    background-color: {t_map["surface"]} !important;
    color: {t_map["text"]} !important;
    border: 1px solid {t_map["border_strong"]} !important;
    border-radius: 6px !important;
    font-weight: 500 !important;
    font-size: 0.74rem !important;
    padding: 0.30rem 0.40rem !important;
    white-space: nowrap !important;
    box-shadow: none !important;
    transition: border-color 0.15s ease, color 0.15s ease, background-color 0.15s ease !important;
}}
[data-testid="stBaseButton-secondary"]:hover, .stButton > button:hover {{
    border-color: {t_map["primary"]} !important;
    color: {t_map["primary"]} !important;
    background-color: {t_map["info_bg"]} !important;
}}

/* Slider & Toggle Accents */
[data-testid="stSlider"] [role="slider"] {{
    background-color: {t_map["primary"]} !important;
    border-color: {t_map["secondary"]} !important;
}}
[data-testid="stToggle"] input:checked + div,
[data-testid="stCheckbox"] input:checked + div {{
    background-color: {t_map["primary"]} !important;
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
    background-color: {t_map["surface"]} !important;
    background: {t_map["surface"]} !important;
    border-color: {t_map["border"]} !important;
    color: {t_map["text"]} !important;
}}
[data-testid="stSelectbox"] div[data-baseweb="select"],
[data-testid="stMultiSelect"] div[data-baseweb="select"],
[data-testid="stNumberInputContainer"] {{
    border: 1px solid {t_map["border"]} !important;
    border-radius: 6px !important;
}}
[data-testid="stSelectbox"] span,
[data-testid="stSelectbox"] input,
[data-testid="stSelectbox"] p,
[data-testid="stMultiSelect"] input,
[data-baseweb="select"] *,
[data-baseweb="input"] input,
[data-testid="stNumberInputContainer"] input {{
    color: {t_map["text"]} !important;
    -webkit-text-fill-color: {t_map["text"]} !important;
    caret-color: {t_map["text"]} !important;
}}
[data-testid="stSelectbox"] svg,
[data-testid="stMultiSelect"] svg,
[data-testid="stNumberInputContainer"] svg {{
    fill: {t_map["muted"]} !important;
    color: {t_map["muted"]} !important;
}}
[data-baseweb="popover"],
[data-baseweb="menu"],
[role="listbox"] {{
    background-color: {t_map["card"]} !important;
    border: 1px solid {t_map["border_strong"]} !important;
}}
[role="option"] {{
    background-color: {t_map["card"]} !important;
    color: {t_map["text"]} !important;
    font-size: 0.84rem !important;
}}
[role="option"]:hover,
[role="option"][aria-selected="true"] {{
    background-color: {t_map["surface"]} !important;
    color: {t_map["primary"]} !important;
}}
[data-testid="stMultiSelect"] span[data-baseweb="tag"] {{
    background-color: {t_map["info_bg"]} !important;
    border: 1px solid {t_map["primary"]} !important;
    color: {t_map["primary"]} !important;
}}
[data-testid="stMultiSelect"] span[data-baseweb="tag"] span {{
    color: {t_map["text"]} !important;
    -webkit-text-fill-color: {t_map["text"]} !important;
}}
[data-testid="stExpander"] {{
    background-color: {t_map["card"]} !important;
    border: 1px solid {t_map["border"]} !important;
    border-radius: 8px !important;
}}
[data-testid="stRadio"] label p {{
    color: {t_map["text"]} !important;
    font-size: 0.83rem !important;
}}

/* Underline Heritage Tabs */
[data-testid="stTabs"] [role="tablist"] {{
    background: transparent !important;
    border-bottom: 1px solid {t_map["border_strong"]} !important;
    gap: 6px;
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
    color: {t_map["subtle"]} !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
    letter-spacing: -0.01em;
    transition: color 0.15s ease, border-color 0.15s ease !important;
}}
[data-testid="stTabs"] [role="tab"]:hover {{
    color: {t_map["text"]} !important;
}}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{
    color: {t_map["primary"]} !important;
    font-weight: 600 !important;
    border-bottom: 2px solid {t_map["secondary"]} !important;
}}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{
    display: none !important;
}}

/* Sidebar Aurelia Crest & Wordmark */
.ed-sidebar-brand {{
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 4px 2px 14px 2px;
    border-bottom: 1px solid {t_map["border_strong"]};
    margin-bottom: 12px;
}}
.ed-logo {{
    width: 36px;
    height: 36px;
    border-radius: 8px;
    background: {t_map["logo_bg"]};
    border: 1px solid {t_map["logo_accent"]};
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: {t_map["shadow"]};
}}
.ed-brand-name {{
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.00rem;
    font-weight: 700;
    color: {t_map["text"]} !important;
    line-height: 1.12;
    letter-spacing: -0.02em;
}}
.ed-brand-est {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.59rem;
    font-weight: 600;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    color: {t_map["secondary"]} !important;
    margin-top: 2px;
}}
.ed-brand-sub {{
    font-size: 0.69rem;
    color: {t_map["subtle"]} !important;
    font-weight: 500;
    margin-top: 1px;
}}

/* Editorial Header */
.ed-header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 12px;
    padding: 4px 0 14px 0;
    border-top: 1px solid {t_map["border"]};
    border-bottom: 1px solid {t_map["border_strong"]};
    margin-bottom: 10px;
}}
.ed-header-eyebrow {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.67rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.10em;
    color: {t_map["secondary"]} !important;
    margin-bottom: 5px;
}}
.ed-header-title {{
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.76rem;
    font-weight: 600;
    color: {t_map["text"]} !important;
    letter-spacing: -0.025em;
    line-height: 1.14;
    margin: 0;
}}
.ed-header-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
}}
.ed-meta-chip {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.71rem;
    font-weight: 500;
    color: {t_map["muted"]} !important;
    background: {t_map["card"]};
    border: 1px solid {t_map["border_strong"]};
    padding: 4px 10px;
    border-radius: 5px;
}}
.ed-dot {{
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: {t_map["positive"]};
    margin-right: 6px;
    vertical-align: middle;
}}
.ed-disclosure {{
    font-size: 0.78rem;
    color: {t_map["subtle"]} !important;
    margin: 0 0 14px 0;
    line-height: 1.48;
}}
.ed-disclosure strong {{
    color: {t_map["muted"]} !important;
    font-weight: 600;
}}
.ed-disclosure code {{
    background-color: {t_map["surface"]} !important;
    color: {t_map["primary"]} !important;
    border: 1px solid {t_map["border"]} !important;
    border-radius: 4px;
    padding: 1px 5px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.71rem;
}}

/* Section Headers with Brass Left Rule */
.ed-section {{
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.00rem;
    font-weight: 600;
    color: {t_map["text"]} !important;
    letter-spacing: -0.015em;
    border-left: 3px solid {t_map["secondary"]};
    padding-left: 10px;
    margin: 14px 0 8px 0;
    line-height: 1.25;
}}
.ed-section-sub {{
    font-size: 0.77rem;
    color: {t_map["subtle"]} !important;
    margin: -3px 0 10px 13px;
}}

/* Minimalist KPI Grid */
.ed-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px;
    margin: 6px 0 18px 0;
}}
.ed-kpi-card {{
    background: {t_map["card"]};
    border: 1px solid {t_map["border"]};
    border-top: 2px solid {t_map["border_strong"]};
    border-radius: 8px;
    padding: 15px 16px;
    box-shadow: {t_map["shadow"]};
}}
.ed-kpi-label {{
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: {t_map["subtle"]} !important;
    margin-bottom: 8px;
}}
.ed-kpi-value {{
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.36rem;
    font-weight: 700;
    color: {t_map["text"]} !important;
    letter-spacing: -0.02em;
    line-height: 1.15;
    margin-bottom: 8px;
}}
.ed-kpi-delta {{
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.69rem;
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
    background: {t_map["card"]};
    border: 1px solid {t_map["border"]};
    border-radius: 9px;
    padding: 18px 20px;
    box-shadow: {t_map["shadow"]};
}}
.ed-quote-card-featured {{
    border: 1.5px solid {t_map["primary"]};
    border-top: 3px solid {t_map["secondary"]};
    background: {t_map["card"]};
}}
.ed-quote-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    margin-bottom: 10px;
}}
.ed-quote-kicker {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: {t_map["subtle"]} !important;
}}
.ed-pill {{
    font-size: 0.65rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    letter-spacing: 0.02em;
    white-space: nowrap;
}}
.ed-quote-name {{
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.04rem;
    font-weight: 600;
    color: {t_map["text"]} !important;
    margin: 0 0 2px 0;
}}
.ed-quote-desc {{
    font-size: 0.76rem;
    color: {t_map["subtle"]} !important;
    margin: 0 0 12px 0;
}}
.ed-quote-price {{
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.72rem;
    font-weight: 700;
    color: {t_map["text"]} !important;
    letter-spacing: -0.03em;
    line-height: 1.1;
}}
.ed-quote-sub {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.70rem;
    color: {t_map["subtle"]} !important;
    margin: 5px 0 12px 0;
}}
.ed-quote-rows {{
    border-top: 1px solid {t_map["border"]};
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
    color: {t_map["muted"]} !important;
}}
.ed-quote-row strong {{
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.78rem;
    font-weight: 600;
    color: {t_map["text"]} !important;
}}

/* Bespoke Data Table */
.ed-table-wrap {{
    background: {t_map["card"]};
    border: 1px solid {t_map["border"]};
    border-radius: 8px;
    overflow-x: auto;
    box-shadow: {t_map["shadow"]};
    margin-bottom: 14px;
}}
.ed-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.80rem;
}}
.ed-table thead th {{
    background: {t_map["surface"]};
    color: {t_map["muted"]} !important;
    font-weight: 600;
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 9px 12px;
    text-align: left;
    border-bottom: 1px solid {t_map["border_strong"]};
    white-space: nowrap;
}}
.ed-table thead th.num,
.ed-table tbody td.num {{
    text-align: right;
    font-family: 'IBM Plex Mono', monospace;
    font-variant-numeric: tabular-nums;
}}
.ed-table tbody td {{
    padding: 9px 12px;
    color: {t_map["text"]} !important;
    border-bottom: 1px solid {t_map["border"]};
    white-space: nowrap;
}}
.ed-table tbody tr:last-child td {{
    border-bottom: none;
}}
.ed-table tbody tr:hover td {{
    background: {t_map["surface"]};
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


def render_sidebar_brand_html(theme: dict[str, str], lang: str = "EN") -> str:
    code = normalize_lang(lang)
    svg = (
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M12 2.2L20 5.5V11.8C20 16.7 16.6 20.4 12 22C7.4 20.4 4 16.7 4 11.8V5.5L12 2.2Z" '
        f'stroke="{theme["logo_fg"]}" stroke-width="1.35" stroke-linejoin="round"/>'
        f'<path d="M12 6.4L16.2 16.8M12 6.4L7.8 16.8" stroke="{theme["logo_fg"]}" stroke-width="1.45" stroke-linecap="round"/>'
        f'<path d="M9.6 13.4H14.4" stroke="{theme["logo_accent"]}" stroke-width="1.4" stroke-linecap="round"/>'
        f'<polygon points="12,3.9 13.1,5.1 12,6.3 10.9,5.1" fill="{theme["logo_accent"]}"/>'
        "</svg>"
    )
    return (
        f'<div class="ed-sidebar-brand">'
        f'<div class="ed-logo">{svg}</div>'
        f"<div>"
        f'<div class="ed-brand-name">{escape(t("brand_name", code))}</div>'
        f'<div class="ed-brand-est">{escape(t("brand_est", code))}</div>'
        f'<div class="ed-brand-sub">{escape(t("brand_sub", code))}</div>'
        f"</div></div>"
    )


def render_topbar_brand_html(theme: dict[str, str], lang: str = "EN") -> str:
    code = normalize_lang(lang)
    return (
        f'<div class="au-topbar-strip" style="color:{theme["secondary"]} !important;">'
        f'<span class="au-topbar-dot"></span>{escape(t("topbar_eyebrow", code))}'
        f"</div>"
    )


def render_header_html(
    theme: dict[str, str],
    is_dark: bool,
    demo_mode: bool,
    policy_count_label: str,
    lang: str = "EN",
) -> str:
    code = normalize_lang(lang)
    mode_chip = t("chip_dark", code) if is_dark else t("chip_light", code)
    data_chip = (
        t("chip_demo", code, count=escape(policy_count_label))
        if demo_mode
        else t("chip_real", code, count=escape(policy_count_label))
    )
    disclosure = (
        t("disclosure_demo", code, count=escape(policy_count_label))
        if demo_mode
        else t("disclosure_real", code)
    )
    return f"""
<div class="ed-header">
  <div>
    <div class="ed-header-eyebrow">{escape(t("header_eyebrow", code))}</div>
    <div class="ed-header-title">{escape(t("header_title", code))}</div>
  </div>
  <div class="ed-header-meta">
    <span class="ed-meta-chip"><span class="ed-dot"></span>{data_chip}</span>
    <span class="ed-meta-chip">Norm. Gini 0.3490</span>
    <span class="ed-meta-chip">{escape(mode_chip)}</span>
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
    lang: str = "EN",
) -> str:
    code = normalize_lang(lang)
    glm = scored["glm"]
    xgb = scored["xgboost"]
    tw = scored.get("xgboost_tweedie")

    tier = scored["risk_tier"]
    t_fg, t_bg = _tone_pair(STATUS_TONES.get(tier, "info"), theme)
    tier_label = translate_status(tier, code)
    sub_line = escape(t("quote_sub", code, exp=exposure, load=loading * 100))

    glm_card = f"""
<div class="ed-quote-card">
  <div class="ed-quote-top">
    <span class="ed-quote-kicker">{escape(t("quote_glm_kicker", code))}</span>
    <span class="ed-pill" style="color:{theme["muted"]};background:{theme["surface"]};">{escape(t("quote_glm_pill", code))}</span>
  </div>
  <div class="ed-quote-name">{escape(t("quote_glm_name", code))}</div>
  <div class="ed-quote-desc">{escape(t("quote_glm_desc", code))}</div>
  <div class="ed-quote-price">€{glm["technical_quote"]:,.2f}</div>
  <div class="ed-quote-sub">{sub_line}</div>
  <div class="ed-quote-rows">
    <div class="ed-quote-row"><span>{escape(t("q_ann_freq", code))}</span><strong>{glm["frequency"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_claim_prob", code))}</span><strong>{glm["claim_probability"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_exp_sev", code))}</span><strong>€{glm["severity"]:,.0f}</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_pure_prem", code))}</span><strong>€{glm["pure_premium"]:,.2f}</strong></div>
  </div>
</div>
"""

    xgb_card = f"""
<div class="ed-quote-card ed-quote-card-featured">
  <div class="ed-quote-top">
    <span class="ed-quote-kicker" style="color:{theme["primary"]} !important;">{escape(t("quote_xgb_kicker", code))}</span>
    <span class="ed-pill" style="color:{t_fg};background:{t_bg};">{escape(tier_label)} · {scored["risk_index_vs_portfolio"]:.2f}x</span>
  </div>
  <div class="ed-quote-name">{escape(t("quote_xgb_name", code))}</div>
  <div class="ed-quote-desc">{escape(t("quote_xgb_desc", code))}</div>
  <div class="ed-quote-price" style="color:{theme["primary"]} !important;">€{xgb["technical_quote"]:,.2f}</div>
  <div class="ed-quote-sub">{sub_line}</div>
  <div class="ed-quote-rows">
    <div class="ed-quote-row"><span>{escape(t("q_ann_freq", code))}</span><strong>{xgb["frequency"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_claim_prob", code))}</span><strong>{xgb["claim_probability"] * 100:.2f}%</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_exp_sev", code))}</span><strong>€{xgb["severity"]:,.0f}</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_pure_prem", code))}</span><strong>€{xgb["pure_premium"]:,.2f}</strong></div>
  </div>
</div>
"""

    if tw:
        tw_card = f"""
<div class="ed-quote-card">
  <div class="ed-quote-top">
    <span class="ed-quote-kicker">{escape(t("quote_tw_kicker", code))}</span>
    <span class="ed-pill" style="color:{theme["secondary"]};background:{theme["brass_bg"]};">{escape(t("quote_tw_pill", code))}</span>
  </div>
  <div class="ed-quote-name">{escape(t("quote_tw_name", code))}</div>
  <div class="ed-quote-desc">{escape(t("quote_tw_desc", code))}</div>
  <div class="ed-quote-price">€{tw["technical_quote"]:,.2f}</div>
  <div class="ed-quote-sub">{sub_line}</div>
  <div class="ed-quote-rows">
    <div class="ed-quote-row"><span>{escape(t("q_model_struct", code))}</span><strong>{escape(t("q_direct_tweedie", code))}</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_exp_loss", code))}</span><strong>€{tw["expected_loss"]:,.2f}</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_pure_prem", code))}</span><strong>€{tw["pure_premium"]:,.2f}</strong></div>
    <div class="ed-quote-row"><span>{escape(t("q_ref_gini", code))}</span><strong>0.3248</strong></div>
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
    lang: str = "EN",
) -> str:
    """Render a crisp, theme-aware HTML table with localized status badges."""
    code = normalize_lang(lang)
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
                disp = translate_status(val, code)
                content = f'<span class="ed-badge" style="color:{fg};background:{bg};">{escape(disp)}</span>'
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
    """Apply consistent Aurelia Assurance Light/Dark typography & styling to Plotly figures."""
    fig.update_layout(
        paper_bgcolor=theme["card"],
        plot_bgcolor=theme["card"],
        font={"family": "DM Sans, sans-serif", "color": theme["text"], "size": 11.5},
        title_font={"family": "Fraunces, Georgia, serif", "color": theme["text"], "size": 14},
        height=height,
        hoverlabel={"bgcolor": theme["hover_bg"], "font_color": theme["hover_text"], "bordercolor": theme["border_strong"]},
        legend={"font": {"color": theme["muted"], "size": 11}, "bgcolor": "rgba(0,0,0,0)"},
        margin=margin or {"l": 24, "r": 24, "t": 46, "b": 38},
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
