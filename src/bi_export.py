"""Power BI CSV export & executive KPI dashboard screenshot renderer."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import gridspec
from matplotlib.patches import FancyBboxPatch
from sqlalchemy import create_engine, text

from src.config import BI_EXPORT_DIR, BI_SCREENSHOTS_DIR, REPORTS_DIR, get_database_url

STAR_TABLES = ["dim_region", "dim_date", "dim_policy", "fact_claims"]
DRIV_AGE_ORDER = ["18-24", "25-34", "35-49", "50-64", "65+"]
BM_BAND_ORDER = ["50 (Max Bonus)", "51-75", "76-99", "100-125", "126+"]

NAVY = "#0f2942"
BLUE = "#1d6fa5"
TEAL = "#1f9d8b"
AMBER = "#e08e0b"
CRIMSON = "#c0392b"
SLATE = "#4a5568"
BG_LIGHT = "#f4f6f9"


def load_dw_views_and_tables(
    db_url: str,
    export_tables: bool = True,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Load the 4 SQL KPI views (and optionally the 4 star schema tables) from the DW."""
    engine = create_engine(db_url)
    with engine.connect() as conn:
        views = {
            "vw_portfolio_kpi_summary": pd.read_sql_query(
                text("SELECT * FROM vw_portfolio_kpi_summary"), conn
            ),
            "vw_region_kpi": pd.read_sql_query(
                text("SELECT * FROM vw_region_kpi ORDER BY loss_ratio_rank ASC"), conn
            ),
            "vw_monthly_kpi_trend": pd.read_sql_query(
                text("SELECT * FROM vw_monthly_kpi_trend ORDER BY year_month ASC"), conn
            ),
            "vw_risk_segment_kpi": pd.read_sql_query(
                text("SELECT * FROM vw_risk_segment_kpi ORDER BY frequency_risk_rank ASC"), conn
            ),
        }
        tables: dict[str, pd.DataFrame] = {}
        if export_tables:
            for tbl in STAR_TABLES:
                tables[tbl] = pd.read_sql_query(text(f"SELECT * FROM {tbl}"), conn)
    return views, tables


def _export_csvs(
    csv_dir: Path,
    views: dict[str, pd.DataFrame],
    tables: dict[str, pd.DataFrame],
) -> dict[str, int]:
    csv_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for name, df in tables.items():
        df.to_csv(csv_dir / f"{name}.csv", index=False)
        counts[f"{name}.csv"] = len(df)

    view_file_map = {
        "vw_region_kpi": "kpi_region_summary.csv",
        "vw_monthly_kpi_trend": "kpi_monthly_trend.csv",
        "vw_risk_segment_kpi": "kpi_risk_segments.csv",
    }
    for vname, fname in view_file_map.items():
        views[vname].to_csv(csv_dir / fname, index=False)
        counts[fname] = len(views[vname])
    return counts


def _draw_kpi_card(
    ax: plt.Axes,
    title: str,
    value: str,
    subtitle: str,
    accent_color: str,
) -> None:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    card = FancyBboxPatch(
        (0.03, 0.08),
        0.94,
        0.84,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor="white",
        edgecolor="#dbe2ea",
        linewidth=1.2,
    )
    ax.add_patch(card)
    # Top accent bar
    ax.plot([0.08, 0.92], [0.90, 0.90], color=accent_color, linewidth=4.0, solid_capstyle="round")
    ax.text(0.5, 0.68, title, ha="center", va="center", fontsize=10, color=SLATE, fontweight="bold")
    ax.text(0.5, 0.42, value, ha="center", va="center", fontsize=18, color=NAVY, fontweight="bold")
    ax.text(0.5, 0.19, subtitle, ha="center", va="center", fontsize=8.5, color="#6b7280")


def render_executive_overview(views: dict[str, pd.DataFrame], out_path: Path) -> None:
    """Render Power BI-style executive KPI summary & monthly trend dashboard."""
    port = views["vw_portfolio_kpi_summary"].iloc[0]
    trend = views["vw_monthly_kpi_trend"].sort_values("year_month").reset_index(drop=True)

    fig = plt.figure(figsize=(15, 8.8), facecolor=BG_LIGHT)
    gs = gridspec.GridSpec(
        3,
        5,
        height_ratios=[0.62, 1.05, 2.35],
        hspace=0.40,
        wspace=0.22,
        left=0.05,
        right=0.95,
        top=0.96,
        bottom=0.10,
    )
    gs_charts = gridspec.GridSpecFromSubplotSpec(
        1,
        2,
        subplot_spec=gs[2, :],
        width_ratios=[1.48, 1.0],
        wspace=0.28,
    )

    # Banner
    ax_banner = fig.add_subplot(gs[0, :])
    ax_banner.set_facecolor(NAVY)
    ax_banner.set_xticks([])
    ax_banner.set_yticks([])
    for spine in ax_banner.spines.values():
        spine.set_visible(False)
    ax_banner.text(
        0.02,
        0.60,
        "EXECUTIVE INSURANCE PRICING & CLAIMS OVERVIEW",
        color="white",
        fontsize=15.5,
        fontweight="bold",
        va="center",
    )
    ax_banner.text(
        0.02,
        0.24,
        "Star Schema DW (freMTPL2)  |  SQL KPI Views & Power BI DAX Mirror  |  Target Loss Ratio: 85.0%",
        color="#cbd5e1",
        fontsize=9.5,
        va="center",
    )

    # 5 KPI Cards
    loss_ratio = float(port["loss_ratio"])
    lr_color = TEAL if loss_ratio <= 0.85 else (AMBER if loss_ratio <= 1.0 else CRIMSON)
    cards = [
        ("POLICIES", f"{int(port['policy_count']):,}", "Active in Star Schema", BLUE),
        ("TOTAL EXPOSURE", f"{float(port['total_exposure']):,.0f}", "Policy-Years (capped <=1.0)", BLUE),
        ("CLAIM FREQUENCY", f"{float(port['claim_frequency']) * 100:.2f}%", f"{int(port['total_claims']):,} reconciled claims", TEAL),
        ("CLAIM SEVERITY", f"€{float(port['claim_severity']):,.0f}", f"Pure Prem: €{float(port['pure_premium']):,.2f}", AMBER),
        ("LOSS RATIO", f"{loss_ratio * 100:.1f}%", f"Target Gap: {(loss_ratio - 0.85) * 100:+.1f} pp", lr_color),
    ]
    for idx, (title, val, sub, color) in enumerate(cards):
        ax_c = fig.add_subplot(gs[1, idx])
        ax_c.set_facecolor(BG_LIGHT)
        _draw_kpi_card(ax_c, title, val, sub, color)

    # Left Chart: Monthly Claim Amount (bars) + Rolling 3M Loss Ratio (line)
    ax_l = fig.add_subplot(gs_charts[0, 0])
    ax_l.set_facecolor("white")
    x = np.arange(len(trend))
    claim_millions = trend["total_claim_amount"].to_numpy(dtype=float) / 1e6
    bars = ax_l.bar(x, claim_millions, color=BLUE, alpha=0.82, width=0.68, label="Monthly Claim Amount (€M)")
    ax_l.set_ylabel("Claim Amount (€M)", color=NAVY, fontsize=10, fontweight="bold")
    ax_l.set_xticks(x[::2])
    ax_l.set_xticklabels(trend["year_month"].iloc[::2].tolist(), rotation=35, ha="right", fontsize=8.5)
    ax_l.set_title("Monthly Claim Severity & Rolling 3M Loss Ratio", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax_l.grid(axis="y", linestyle="--", alpha=0.35)

    ax_l2 = ax_l.twinx()
    roll_lr = trend["rolling_3m_loss_ratio"].to_numpy(dtype=float) * 100.0
    line = ax_l2.plot(x, roll_lr, color=CRIMSON, marker="o", markersize=4, linewidth=2.0, label="Rolling 3M Loss Ratio (%)")
    target = ax_l2.axhline(85.0, color=TEAL, linestyle="--", linewidth=1.3, label="Target LR (85%)")
    ax_l2.set_ylabel("Loss Ratio (%)", color=CRIMSON, fontsize=10, fontweight="bold")
    ax_l2.tick_params(axis="y", labelcolor=CRIMSON)

    handles = [bars, line[0], target]
    labels = [h.get_label() for h in handles]
    ax_l.legend(handles, labels, loc="upper left", fontsize=8.5, frameon=True, facecolor="white")

    # Right Chart: YTD Cumulative Claim Amount by Year (2023 vs 2024)
    ax_r = fig.add_subplot(gs_charts[0, 1])
    ax_r.set_facecolor("white")
    palette = {2023: "#64748b", 2024: BLUE}
    for yr, grp in trend.groupby("year"):
        grp_s = grp.sort_values("month")
        ax_r.plot(
            grp_s["month"],
            grp_s["ytd_claim_amount"] / 1e6,
            marker="o",
            linewidth=2.3,
            color=palette.get(int(yr), TEAL),
            label=f"YTD {int(yr)}",
        )
    ax_r.set_title("YTD Cumulative Claim Amount (YoY)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax_r.set_xlabel("Month", fontsize=10, color=SLATE)
    ax_r.set_ylabel("Cumulative Claims (€M)", fontsize=10, color=NAVY, fontweight="bold")
    ax_r.set_xticks(range(1, 13))
    ax_r.grid(True, linestyle="--", alpha=0.35)
    ax_r.legend(loc="upper left", fontsize=9, frameon=True, facecolor="white")

    fig.text(
        0.05,
        0.02,
        "Note: Raw freMTPL2 lacks actual insurer tariff premiums and policy dates; estimated_premium and policy_date (2023–2024) are deterministic derived enrichments.",
        fontsize=8,
        color="#6b7280",
        style="italic",
    )
    fig.savefig(out_path, dpi=150, facecolor=BG_LIGHT)
    plt.close(fig)


def render_regional_performance(views: dict[str, pd.DataFrame], out_path: Path) -> None:
    """Render regional loss ratio ranking and frequency-vs-severity risk bubble chart."""
    reg = views["vw_region_kpi"].copy()
    port_lr = float(views["vw_portfolio_kpi_summary"].iloc[0]["loss_ratio"])
    top_reg = reg.sort_values("loss_ratio", ascending=False).head(15).sort_values("loss_ratio", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 7.2), facecolor=BG_LIGHT, gridspec_kw={"width_ratios": [1.08, 1.0]})
    fig.suptitle("Regional Underwriting Performance & Loss Ratio Ranking", fontsize=15, fontweight="bold", color=NAVY, y=0.96)

    # Left: Horizontal bar chart of top 15 regions by Loss Ratio
    ax1.set_facecolor("white")
    labels = [f"{r['region_code']} - {r['region_name']}" for _, r in top_reg.iterrows()]
    vals = top_reg["loss_ratio"].to_numpy(dtype=float) * 100.0
    colors = [CRIMSON if v > 100 else (AMBER if v > 85 else TEAL) for v in vals]
    y_pos = np.arange(len(labels))
    bars = ax1.barh(y_pos, vals, color=colors, alpha=0.88)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=8.8)
    ax1.axvline(85.0, color=TEAL, linestyle="--", linewidth=1.4, label="Target LR (85%)")
    ax1.axvline(port_lr * 100.0, color=NAVY, linestyle=":", linewidth=1.6, label=f"Portfolio Avg ({port_lr * 100:.1f}%)")
    ax1.set_xlabel("Loss Ratio (%)", fontsize=10, fontweight="bold", color=NAVY)
    ax1.set_title("Top 15 Regions by Loss Ratio", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=8.5, frameon=True, facecolor="white")

    max_v = max(vals) if len(vals) > 0 else 100.0
    ax1.set_xlim(0, max_v * 1.18)
    for bar, v in zip(bars, vals, strict=True):
        ax1.text(v + max_v * 0.015, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8, color=NAVY)

    # Right: Frequency vs Severity Bubble Scatter
    ax2.set_facecolor("white")
    freq_pct = reg["claim_frequency"].to_numpy(dtype=float) * 100.0
    sev_eur = reg["claim_severity"].to_numpy(dtype=float)
    exp_share = reg["exposure_share"].to_numpy(dtype=float)
    lr_pct = reg["loss_ratio"].to_numpy(dtype=float) * 100.0
    sizes = np.clip(exp_share * 4200.0, 90.0, 1800.0)

    sc = ax2.scatter(
        freq_pct,
        sev_eur,
        s=sizes,
        c=lr_pct,
        cmap="RdYlGn_r",
        alpha=0.84,
        edgecolors=NAVY,
        linewidths=0.7,
    )
    cbar = fig.colorbar(sc, ax=ax2, pad=0.02)
    cbar.set_label("Loss Ratio (%)", fontsize=9.5, color=NAVY)

    # Annotate top 5 highest claim share or highest loss ratio regions
    annotate_codes = set(reg.nlargest(3, "loss_ratio")["region_code"]).union(
        set(reg.nlargest(4, "exposure_share")["region_code"])
    )
    for _, r in reg[reg["region_code"].isin(annotate_codes)].iterrows():
        ax2.annotate(
            str(r["region_code"]),
            (float(r["claim_frequency"]) * 100.0, float(r["claim_severity"])),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8.5,
            fontweight="bold",
            color=NAVY,
        )

    ax2.set_xlabel("Claim Frequency (%)", fontsize=10, fontweight="bold", color=NAVY)
    ax2.set_ylabel("Claim Severity (€)", fontsize=10, fontweight="bold", color=NAVY)
    ax2.set_xlim(float(freq_pct.min()) - 0.30, float(freq_pct.max()) + 0.50)
    ax2.set_title("Frequency vs. Severity (Bubble Size = Exposure Share)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax2.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout(rect=[0.01, 0.03, 0.99, 0.92])
    fig.savefig(out_path, dpi=150, facecolor=BG_LIGHT)
    plt.close(fig)


def render_risk_segment_heatmap(views: dict[str, pd.DataFrame], out_path: Path) -> None:
    """Render side-by-side Claim Frequency and Loss Ratio heatmaps by driver age x bonus-malus."""
    seg = views["vw_risk_segment_kpi"].copy()
    agg = (
        seg.groupby(["driv_age_band", "bonus_malus_band"], as_index=False)
        .agg(
            total_exposure=("total_exposure", "sum"),
            total_claims=("total_claims", "sum"),
            total_claim_amount=("total_claim_amount", "sum"),
            total_estimated_premium=("total_estimated_premium", "sum"),
        )
    )
    agg["claim_frequency_pct"] = (agg["total_claims"] / agg["total_exposure"].replace(0, np.nan)) * 100.0
    agg["loss_ratio_pct"] = (agg["total_claim_amount"] / agg["total_estimated_premium"].replace(0, np.nan)) * 100.0

    age_order = [a for a in DRIV_AGE_ORDER if a in set(agg["driv_age_band"])]
    bm_order = [b for b in BM_BAND_ORDER if b in set(agg["bonus_malus_band"])]

    freq_piv = agg.pivot(index="driv_age_band", columns="bonus_malus_band", values="claim_frequency_pct").reindex(
        index=age_order, columns=bm_order
    )
    lr_piv = agg.pivot(index="driv_age_band", columns="bonus_malus_band", values="loss_ratio_pct").reindex(
        index=age_order, columns=bm_order
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.2), facecolor=BG_LIGHT)
    fig.suptitle(
        "Risk Segmentation Matrix — Driver Age Band × Bonus-Malus Band",
        fontsize=15,
        fontweight="bold",
        color=NAVY,
        y=0.96,
    )

    sns.heatmap(
        freq_piv,
        annot=True,
        fmt=".1f",
        cmap="YlOrRd",
        linewidths=0.8,
        linecolor="white",
        cbar_kws={"label": "Claim Frequency (%)"},
        ax=ax1,
    )
    ax1.set_title("Claim Frequency (%)", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    ax1.set_xlabel("Bonus-Malus Band", fontsize=10, color=SLATE)
    ax1.set_ylabel("Driver Age Band", fontsize=10, color=SLATE)
    ax1.tick_params(axis="x", rotation=20)

    sns.heatmap(
        lr_piv,
        annot=True,
        fmt=".1f",
        cmap="RdYlGn_r",
        center=100.0,
        linewidths=0.8,
        linecolor="white",
        cbar_kws={"label": "Loss Ratio (%)"},
        ax=ax2,
    )
    ax2.set_title("Loss Ratio (%) — Green <= 85%, Red > 100%", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    ax2.set_xlabel("Bonus-Malus Band", fontsize=10, color=SLATE)
    ax2.set_ylabel("")
    ax2.tick_params(axis="x", rotation=20)

    fig.tight_layout(rect=[0.01, 0.03, 0.99, 0.91])
    fig.savefig(out_path, dpi=150, facecolor=BG_LIGHT)
    plt.close(fig)


def _write_bi_report(
    report_path: Path,
    db_url: str,
    views: dict[str, pd.DataFrame],
    csv_counts: dict[str, int],
    screenshots_dir: Path,
) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    port = views["vw_portfolio_kpi_summary"].iloc[0]
    db_label = "SQLite fallback" if db_url.startswith("sqlite:///") else "PostgreSQL"

    lines = [
        "# Faz 3 Power BI DAX, Export & Yönetici Dashboard Raporu",
        "",
        f"- **Veri Kaynağı:** `{db_label}`",
        "- **DAX Ölçü Dokümantasyonu:** [bi/dax_measures.md](../bi/dax_measures.md)",
        "",
        "## 1. Dashboard Kartlarında Kullanılan Gerçek KPI Değerleri",
        "",
        "| KPI | Değer |",
        "|---|---:|",
        f"| Poliçe Sayısı | {int(port['policy_count']):,} |",
        f"| Toplam Maruziyet (Exposure) | {float(port['total_exposure']):,.2f} |",
        f"| Toplam Hasar Adedi | {int(port['total_claims']):,} |",
        f"| Hasar Frekansı | {float(port['claim_frequency']) * 100:.2f}% |",
        f"| Hasar Şiddeti (Ort. Hasar) | €{float(port['claim_severity']):,.2f} |",
        f"| Saf Prim (Pure Premium) | €{float(port['pure_premium']):,.2f} |",
        f"| Hasar / Prim Oranı (Loss Ratio) | {float(port['loss_ratio']) * 100:.2f}% |",
        "",
        "## 2. Power BI İçe Aktarım CSV Çıktıları (`data/processed/bi_export/`)",
        "",
        "| Dosya | Satır Sayısı |",
        "|---|---:|",
    ]
    for fname, count in csv_counts.items():
        lines.append(f"| `{fname}` | {count:,} |")

    lines.extend([
        "",
        f"## 3. Üretilen Yönetici Dashboard Görselleri (`{screenshots_dir.as_posix()}`)",
        "- `01_executive_kpi_overview.png` — Yönetici KPI kartları, aylık hasar/3A rolling Loss Ratio ve YTD YoY karşılaştırma",
        "- `02_regional_loss_ratio_map.png` — En yüksek Loss Ratio'lu 15 bölge sıralaması ve Frekans vs Şiddet balon grafiği",
        "- `03_risk_segment_heatmap.png` — Sürücü yaşı × Bonus-Malus hasar frekansı ve Loss Ratio ısı haritaları",
    ])
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_bi_assets(
    db_url: str | None = None,
    screenshots_dir: Path = BI_SCREENSHOTS_DIR,
    csv_dir: Path = BI_EXPORT_DIR,
    report_path: Path | None = None,
) -> dict[str, int]:
    """Export star schema CSVs and render 3 executive KPI dashboard PNG screenshots."""
    resolved_url = db_url or get_database_url()
    screenshots_dir = Path(screenshots_dir)
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    views, tables = load_dw_views_and_tables(resolved_url, export_tables=True)
    csv_counts = _export_csvs(Path(csv_dir), views, tables)

    render_executive_overview(views, screenshots_dir / "01_executive_kpi_overview.png")
    render_regional_performance(views, screenshots_dir / "02_regional_loss_ratio_map.png")
    render_risk_segment_heatmap(views, screenshots_dir / "03_risk_segment_heatmap.png")

    if report_path is not None:
        _write_bi_report(Path(report_path), resolved_url, views, csv_counts, screenshots_dir)

    return csv_counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Power BI CSVs and render executive BI dashboard PNGs")
    parser.add_argument("--db-url", type=str, default=None)
    parser.add_argument("--screenshots-dir", type=str, default=str(BI_SCREENSHOTS_DIR))
    parser.add_argument("--csv-dir", type=str, default=str(BI_EXPORT_DIR))
    parser.add_argument("--report", type=str, default=str(REPORTS_DIR / "faz3_bi_report.md"))
    args = parser.parse_args()

    counts = generate_bi_assets(
        db_url=args.db_url,
        screenshots_dir=Path(args.screenshots_dir),
        csv_dir=Path(args.csv_dir),
        report_path=Path(args.report) if args.report else None,
    )
    print(f"BI export & dashboard screenshots complete: {len(counts)} CSVs exported, 3 PNGs rendered.")


if __name__ == "__main__":
    main()
