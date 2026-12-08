"""Publication-quality industrial energy visualizations (PNG + interactive HTML)."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

from src.analytics import (
    run_application_intelligence,
    run_comparative_intelligence,
    run_facility_intelligence,
    run_fuel_intelligence,
    run_geographic_intelligence,
    run_primary_title_intelligence,
    run_temporal_intelligence,
)
from src.statistics import run_statistical_suite

logger = logging.getLogger(__name__)

THEME = {
    "bg": "#0B132B",
    "panel": "#1C2541",
    "grid": "#3A506B",
    "accent": "#00E5FF",
    "green": "#2ECC71",
    "amber": "#F39C12",
    "red": "#E74C3C",
    "purple": "#9B59B6",
    "blue": "#3498DB",
    "text": "#FFFFFF",
    "muted": "#B8C4D9",
}

PALETTE = [
    "#00E5FF",
    "#2ECC71",
    "#F39C12",
    "#3498DB",
    "#9B59B6",
    "#E74C3C",
    "#1ABC9C",
    "#E67E22",
]


def _apply_mpl_theme(fig: plt.Figure, ax: plt.Axes) -> None:
    """Apply the CombustionIQ dark industrial theme to a Matplotlib figure/axes."""
    fig.patch.set_facecolor(THEME["bg"])
    ax.set_facecolor(THEME["panel"])
    ax.tick_params(colors=THEME["muted"], labelsize=9)
    ax.xaxis.label.set_color(THEME["text"])
    ax.yaxis.label.set_color(THEME["text"])
    ax.title.set_color(THEME["text"])
    for spine in ax.spines.values():
        spine.set_color(THEME["grid"])
    ax.grid(color=THEME["grid"], linestyle="--", linewidth=0.5, alpha=0.45)


def _save_fig(fig: plt.Figure, out_path: Path, dpi: int = 300) -> Path:
    """Save figure cleanly with reserved footer space and dark background preserved."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_path


def _add_footer(fig: plt.Figure, note: str) -> None:
    fig.tight_layout(rect=[0.0, 0.04, 1.0, 0.98])
    fig.text(
        0.01,
        0.008,
        note,
        color=THEME["muted"],
        fontsize=8,
        ha="left",
        va="bottom",
    )


def generate_all_visualizations(
    annual_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    charts_dir: str | Path,
    interactive_dir: str | Path,
    *,
    dpi: int = 300,
) -> dict[str, list[Path]]:
    """Generate all 13 required static PNG charts and interactive HTML dashboards."""
    cdir = Path(charts_dir)
    idir = Path(interactive_dir)
    cdir.mkdir(parents=True, exist_ok=True)
    idir.mkdir(parents=True, exist_ok=True)

    fuel_res = run_fuel_intelligence(annual_df)
    fac_res = run_facility_intelligence(annual_df, latest_year_only=True)
    app_res = run_application_intelligence(annual_df)
    geo_res = run_geographic_intelligence(annual_df)
    pt_res = run_primary_title_intelligence(annual_df)
    comp_res = run_comparative_intelligence(annual_df)
    temp_res = run_temporal_intelligence(monthly_df)
    stat_res = run_statistical_suite(annual_df)

    static_files: list[Path] = []
    interactive_files: list[Path] = []
    source_note = "Source: U.S. EIA Form EIA-923 & EIA-860 (Industrial Sectors 6 & 7, 2022–2024). GWhₜ = thermal energy (MMBtu × 0.000293071)."

    # 1. Fuel Consumption Bar Chart (Top 12 Fuels in Million MMBtu & GWh_t)
    top_fuels = fuel_res["by_fuel"].head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6.5))
    _apply_mpl_theme(fig, ax)
    bars = ax.barh(
        top_fuels["fuel_name"],
        top_fuels["total_mmbtu"] / 1e6,
        color=THEME["accent"],
        edgecolor=THEME["panel"],
        height=0.68,
    )
    for bar, (_, row) in zip(bars, top_fuels.iterrows(), strict=False):
        val_m = row["total_mmbtu"] / 1e6
        gwh_k = row["total_gwh_t"] / 1e3
        ax.text(
            bar.get_width() + top_fuels["total_mmbtu"].max() / 1e6 * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{val_m:,.1f}M MMBtu ({gwh_k:,.1f}k GWhₜ | {row['share_pct']:.1f}%)",
            va="center",
            color=THEME["text"],
            fontsize=8.5,
        )
    ax.set_xlim(0, top_fuels["total_mmbtu"].max() / 1e6 * 1.38)
    ax.set_xlabel("Total Thermal Fuel Consumption (Million MMBtu)", fontsize=10, fontweight="bold")
    ax.set_title(
        "Industrial Thermal Energy Consumption by Fuel Type (Top 12 Fuels, 2022–2024)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "01_fuel_consumption_bar.png", dpi=dpi))

    # 2. Fuel Consumption Share Donut Chart (By Fuel Category)
    by_cat = fuel_res["by_fuel_category"]
    fig, ax = plt.subplots(figsize=(9.5, 6.5))
    fig.patch.set_facecolor(THEME["bg"])
    ax.set_facecolor(THEME["bg"])
    wedges, _, autotexts = ax.pie(
        by_cat["total_mmbtu"],
        labels=None,
        autopct=lambda p: f"{p:.1f}%" if p >= 2.0 else "",
        startangle=140,
        colors=PALETTE[: len(by_cat)],
        pctdistance=0.78,
        wedgeprops={"width": 0.44, "edgecolor": THEME["bg"], "linewidth": 2.2},
        textprops={"color": THEME["bg"], "fontweight": "bold", "fontsize": 9.5},
    )
    total_mmbtu_b = by_cat["total_mmbtu"].sum() / 1e9
    total_gwh_m = by_cat["total_gwh_t"].sum() / 1e6
    ax.text(
        0,
        0.04,
        f"{total_mmbtu_b:.2f}B\nMMBtu",
        ha="center",
        va="center",
        color=THEME["text"],
        fontsize=14,
        fontweight="bold",
    )
    ax.text(
        0,
        -0.20,
        f"({total_gwh_m:.2f}M GWhₜ)",
        ha="center",
        va="center",
        color=THEME["accent"],
        fontsize=10,
    )
    legend_labels = [
        f"{r['fuel_category']} — {r['share_pct']:.1f}% ({r['total_mmbtu']/1e6:,.0f}M MMBtu)"
        for _, r in by_cat.iterrows()
    ]
    ax.legend(
        wedges,
        legend_labels,
        title="Fuel Category",
        loc="center left",
        bbox_to_anchor=(0.95, 0.5),
        frameon=True,
        facecolor=THEME["panel"],
        edgecolor=THEME["grid"],
        labelcolor=THEME["text"],
        title_fontsize=10,
        fontsize=9,
    )
    ax.set_title(
        "Share of Industrial Thermal Energy Consumption by Fuel Category (2022–2024)",
        fontsize=12.5,
        fontweight="bold",
        color=THEME["text"],
        pad=10,
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "02_fuel_share_donut.png", dpi=dpi))

    # 3. Facility Consumption Ranking (Top 15 Facilities in Latest Full Year 2024)
    top_fac = fac_res["facility_summary_latest_year"].head(15).iloc[::-1]
    labels_fac = [f"{r['facility_name']} ({r['state_code']})" for _, r in top_fac.iterrows()]
    fig, ax = plt.subplots(figsize=(11.5, 7))
    _apply_mpl_theme(fig, ax)
    bars = ax.barh(labels_fac, top_fac["total_mmbtu"] / 1e6, color=THEME["green"], height=0.68)
    for bar, (_, row) in zip(bars, top_fac.iterrows(), strict=False):
        ax.text(
            bar.get_width() + top_fac["total_mmbtu"].max() / 1e6 * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{row['total_mmbtu']/1e6:,.1f}M MMBtu ({row['total_gwh_t']/1e3:,.1f}k GWhₜ)",
            va="center",
            color=THEME["text"],
            fontsize=8.5,
        )
    ax.set_xlim(0, top_fac["total_mmbtu"].max() / 1e6 * 1.32)
    ax.set_xlabel("2024 Thermal Energy Consumption (Million MMBtu)", fontsize=10, fontweight="bold")
    ax.set_title(
        "Top 15 Industrial Energy-Consuming Facilities (Reporting Year 2024)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "03_facility_ranking_top15.png", dpi=dpi))

    # 4. Application Consumption Comparison
    by_app = app_res["by_application"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 5.5))
    _apply_mpl_theme(fig, ax)
    bars = ax.barh(
        by_app["application_name"],
        by_app["total_mmbtu"] / 1e6,
        color=THEME["blue"],
        height=0.62,
    )
    for bar, (_, row) in zip(bars, by_app.iterrows(), strict=False):
        ax.text(
            bar.get_width() + by_app["total_mmbtu"].max() / 1e6 * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{row['total_mmbtu']/1e6:,.1f}M MMBtu ({row['share_pct']:.1f}%)",
            va="center",
            color=THEME["text"],
            fontsize=8.5,
        )
    ax.set_xlim(0, by_app["total_mmbtu"].max() / 1e6 * 1.28)
    ax.set_xlabel(
        "Total Thermal Energy Consumption (Million MMBtu)", fontsize=10, fontweight="bold"
    )
    ax.set_title(
        "Industrial Thermal Energy by Prime Mover / Application (2022–2024)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "04_application_consumption.png", dpi=dpi))

    # 5. Geographic Consumption Map (Interactive Plotly HTML + Static PNG Choropleth)
    by_state = geo_res["by_state"]
    fac_geo = geo_res["verified_facility_coordinates"]
    fig_map = px.choropleth(
        by_state,
        locations="state_code",
        locationmode="USA-states",
        color="total_mmbtu",
        scope="usa",
        hover_name="state_name",
        hover_data={
            "state_code": True,
            "facility_count": True,
            "total_mmbtu": ":,.0f",
            "total_gwh_t": ":,.1f",
            "share_pct": ":.2f",
        },
        color_continuous_scale=["#1C2541", "#3A506B", "#00B4D8", "#00E5FF", "#2ECC71"],
        title="CombustionIQ — U.S. Industrial Thermal Energy by State & Facility Locations (2022–2024)",
    )
    # Overlay verified facility scatter points
    fig_map.add_trace(
        go.Scattergeo(
            lon=fac_geo["longitude"],
            lat=fac_geo["latitude"],
            text=fac_geo.apply(
                lambda r: (
                    f"<b>{r['facility_name']}</b><br>"
                    f"{r['city']}, {r['state_code']}<br>"
                    f"Industry: {r['primary_title']}<br>"
                    f"Thermal: {r['total_mmbtu']:,.0f} MMBtu ({r['total_gwh_t']:,.1f} GWhₜ)"
                ),
                axis=1,
            ),
            hoverinfo="text",
            mode="markers",
            name="Industrial Facilities (Verified Coordinates)",
            marker=dict(
                size=np.clip(np.sqrt(fac_geo["total_mmbtu"] / 1e6) * 2.1, 4, 22),
                color="#F39C12",
                opacity=0.72,
                line=dict(width=0.6, color="#FFFFFF"),
            ),
        )
    )
    fig_map.update_layout(
        paper_bgcolor=THEME["bg"],
        plot_bgcolor=THEME["bg"],
        font_color=THEME["text"],
        geo=dict(
            bgcolor=THEME["bg"],
            lakecolor=THEME["bg"],
            landcolor=THEME["panel"],
            subunitcolor=THEME["grid"],
        ),
        margin=dict(l=20, r=20, t=60, b=20),
    )
    map_html = idir / "05_geographic_consumption_map.html"
    fig_map.write_html(str(map_html), include_plotlyjs="cdn")
    interactive_files.append(map_html)

    map_png = cdir / "05_geographic_consumption_map.png"
    try:
        fig_map.write_image(str(map_png), width=1300, height=760, scale=2)
        static_files.append(map_png)
    except Exception as exc:
        logger.warning(
            "Kaleido static map export unavailable (%s); rendering offline spatial PNG.", exc
        )
        conus = fac_geo[
            (fac_geo["longitude"].between(-126.0, -66.0))
            & (fac_geo["latitude"].between(24.0, 50.0))
        ].copy()
        fig, ax = plt.subplots(figsize=(12, 6.8))
        _apply_mpl_theme(fig, ax)
        sc = ax.scatter(
            conus["longitude"],
            conus["latitude"],
            s=np.clip(conus["total_mmbtu"] / 1e6 * 2.6, 12, 320),
            c=np.log10(conus["total_mmbtu"].clip(lower=1.0)),
            cmap="cool",
            alpha=0.78,
            edgecolors=THEME["text"],
            linewidths=0.45,
        )
        # Annotate top facility in distinct states to avoid Gulf Coast text overlap
        top_distinct_states = conus.drop_duplicates(subset=["state_code"]).head(5)
        offsets = [(12, -16), (-115, -22), (10, 12), (10, -14), (-90, 14)]
        for (_, r), (dx, dy) in zip(top_distinct_states.iterrows(), offsets, strict=False):
            ax.annotate(
                f"{r['facility_name'][:20]} ({r['state_code']})",
                (r["longitude"], r["latitude"]),
                xytext=(dx, dy),
                textcoords="offset points",
                color=THEME["text"],
                fontsize=7.8,
                fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=THEME["muted"], lw=0.7),
            )
        cbar = fig.colorbar(sc, ax=ax, pad=0.02)
        cbar.set_label("Log₁₀ Thermal Energy (MMBtu)", color=THEME["text"])
        cbar.ax.tick_params(colors=THEME["muted"])
        ax.set_xlim(-126, -66)
        ax.set_ylim(24, 50)
        ax.set_xlabel("Longitude (°W, Verified EIA-860 Coordinates)", fontweight="bold")
        ax.set_ylabel("Latitude (°N, Verified EIA-860 Coordinates)", fontweight="bold")
        ax.set_title(
            "Spatial Distribution of Contiguous U.S. Industrial Combustion Facilities (2022–2024)",
            fontsize=12.5,
            fontweight="bold",
            pad=12,
        )
        _add_footer(
            fig, source_note + " AK/HI excluded from CONUS bounds; full map in interactive HTML."
        )
        static_files.append(_save_fig(fig, map_png, dpi=dpi))

    # 6. State-Wise Consumption Chart (Top 15 States)
    top_states = by_state.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6.5))
    _apply_mpl_theme(fig, ax)
    bars = ax.barh(
        top_states["state_name"],
        top_states["total_mmbtu"] / 1e6,
        color=THEME["accent"],
        height=0.68,
    )
    for bar, (_, row) in zip(bars, top_states.iterrows(), strict=False):
        ax.text(
            bar.get_width() + top_states["total_mmbtu"].max() / 1e6 * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{row['total_mmbtu']/1e6:,.1f}M MMBtu ({row['share_pct']:.1f}% | {int(row['facility_count'])} plants)",
            va="center",
            color=THEME["text"],
            fontsize=8.5,
        )
    ax.set_xlim(0, top_states["total_mmbtu"].max() / 1e6 * 1.35)
    ax.set_xlabel(
        "Total Thermal Energy Consumption (Million MMBtu)", fontsize=10, fontweight="bold"
    )
    ax.set_title(
        "Top 15 U.S. States by Industrial Thermal Energy Consumption (2022–2024)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "06_state_consumption_top15.png", dpi=dpi))

    # 7. City-Wise Consumption Chart (Top 15 Verified Cities)
    top_cities = geo_res["by_city"].head(15).iloc[::-1]
    city_labels = [f"{r['city']}, {r['state_code']}" for _, r in top_cities.iterrows()]
    fig, ax = plt.subplots(figsize=(11, 6.5))
    _apply_mpl_theme(fig, ax)
    bars = ax.barh(city_labels, top_cities["total_mmbtu"] / 1e6, color=THEME["amber"], height=0.68)
    for bar, (_, row) in zip(bars, top_cities.iterrows(), strict=False):
        ax.text(
            bar.get_width() + top_cities["total_mmbtu"].max() / 1e6 * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{row['total_mmbtu']/1e6:,.1f}M MMBtu ({int(row['facility_count'])} plants)",
            va="center",
            color=THEME["text"],
            fontsize=8.5,
        )
    ax.set_xlim(0, top_cities["total_mmbtu"].max() / 1e6 * 1.32)
    ax.set_xlabel(
        "Total Thermal Energy Consumption (Million MMBtu)", fontsize=10, fontweight="bold"
    )
    ax.set_title(
        "Top 15 Industrial Cities by Thermal Energy Consumption (Verified EIA-860 Locations, 2022–2024)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "07_city_consumption_top15.png", dpi=dpi))

    # 8. Fuel vs Application Heatmap
    f_vs_a = comp_res["fuel_vs_application"] / 1e6
    fig, ax = plt.subplots(figsize=(12, 6))
    fig.patch.set_facecolor(THEME["bg"])
    ax.set_facecolor(THEME["panel"])
    sns.heatmap(
        f_vs_a,
        annot=True,
        fmt=",.1f",
        cmap="YlGnBu",
        linewidths=0.6,
        linecolor=THEME["bg"],
        cbar_kws={"label": "Million MMBtu"},
        ax=ax,
    )
    ax.tick_params(colors=THEME["text"], labelsize=8.5)
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    ax.set_xlabel("Industrial Application (Prime Mover)", color=THEME["text"], fontweight="bold")
    ax.set_ylabel("Fuel Category", color=THEME["text"], fontweight="bold")
    ax.set_title(
        "Fuel Category vs. Industrial Application Heatmap (Million MMBtu, 2022–2024)",
        color=THEME["text"],
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    cbar = ax.collections[0].colorbar
    cbar.ax.yaxis.label.set_color(THEME["text"])
    cbar.ax.tick_params(colors=THEME["muted"])
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "08_fuel_vs_application_heatmap.png", dpi=dpi))

    # 9. Facility vs Fuel Heatmap (Top 20 Facilities)
    fac_vs_f = (comp_res["facility_vs_fuel_top25"] / 1e6).head(20)
    fig, ax = plt.subplots(figsize=(11.5, 8.5))
    fig.patch.set_facecolor(THEME["bg"])
    ax.set_facecolor(THEME["panel"])
    sns.heatmap(
        fac_vs_f,
        annot=True,
        fmt=",.1f",
        cmap="mako",
        linewidths=0.5,
        linecolor=THEME["bg"],
        cbar_kws={"label": "Million MMBtu"},
        ax=ax,
    )
    ax.tick_params(colors=THEME["text"], labelsize=8.5)
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    ax.set_xlabel("Fuel Category", color=THEME["text"], fontweight="bold")
    ax.set_ylabel("Top Industrial Facility", color=THEME["text"], fontweight="bold")
    ax.set_title(
        "Top 20 Industrial Facilities vs. Fuel Category Matrix (Million MMBtu, 2022–2024)",
        color=THEME["text"],
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    cbar = ax.collections[0].colorbar
    cbar.ax.yaxis.label.set_color(THEME["text"])
    cbar.ax.tick_params(colors=THEME["muted"])
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "09_facility_vs_fuel_heatmap.png", dpi=dpi))

    # 10. Primary Title (NAICS) Consumption Chart (Top 15)
    top_pt = pt_res["by_primary_title"].head(15).iloc[::-1]
    pt_labels = [
        (r["primary_title"][:44] + "..." if len(r["primary_title"]) > 47 else r["primary_title"])
        + f" [{r['naics_code']}]"
        for _, r in top_pt.iterrows()
    ]
    fig, ax = plt.subplots(figsize=(12, 7))
    _apply_mpl_theme(fig, ax)
    bars = ax.barh(pt_labels, top_pt["total_mmbtu"] / 1e6, color=THEME["purple"], height=0.68)
    for bar, (_, row) in zip(bars, top_pt.iterrows(), strict=False):
        ax.text(
            bar.get_width() + top_pt["total_mmbtu"].max() / 1e6 * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{row['total_mmbtu']/1e6:,.1f}M MMBtu ({row['share_pct']:.1f}% | {int(row['facility_count'])} plants)",
            va="center",
            color=THEME["text"],
            fontsize=8.3,
        )
    ax.set_xlim(0, top_pt["total_mmbtu"].max() / 1e6 * 1.36)
    ax.set_xlabel(
        "Total Thermal Energy Consumption (Million MMBtu)", fontsize=10, fontweight="bold"
    )
    ax.set_title(
        "Top 15 Primary Title (NAICS Industry) Classifications by Thermal Energy (2022–2024)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "10_primary_title_consumption.png", dpi=dpi))

    # 11. Energy Consumption Distribution Histogram (Log10 Facility Scale)
    fac_totals = stat_res["facility_pareto_concentration"]["pareto_table"]
    log_vals = np.log10(fac_totals["total_mmbtu"].clip(lower=1.0))
    med_val = float(fac_totals["total_mmbtu"].median())
    mean_val = float(fac_totals["total_mmbtu"].mean())
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    _apply_mpl_theme(fig, ax)
    ax.hist(log_vals, bins=24, color=THEME["accent"], edgecolor=THEME["bg"], alpha=0.85)
    ax.axvline(
        np.log10(med_val),
        color=THEME["green"],
        linestyle="--",
        linewidth=2,
        label=f"Median: {med_val/1e6:,.2f}M MMBtu",
    )
    ax.axvline(
        np.log10(mean_val),
        color=THEME["amber"],
        linestyle="-",
        linewidth=2,
        label=f"Mean: {mean_val/1e6:,.2f}M MMBtu",
    )
    xticks = [2, 3, 4, 5, 6, 7, 8]
    ax.set_xticks(xticks)
    ax.set_xticklabels(["100", "1K", "10K", "100K", "1M", "10M", "100M"])
    ax.set_xlabel(
        "Facility Cumulative Thermal Energy (MMBtu, Log₁₀ Scale, 2022–2024)", fontweight="bold"
    )
    ax.set_ylabel("Number of Industrial Facilities", fontweight="bold")
    ax.set_title(
        "Distribution of Industrial Facility Thermal Energy Consumption (Right-Skewed Scale)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.legend(facecolor=THEME["panel"], edgecolor=THEME["grid"], labelcolor=THEME["text"])
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "11_energy_distribution_histogram.png", dpi=dpi))

    # 12. Pareto Chart for Facility Consumption
    pareto = fac_totals.copy()
    p_summary = stat_res["facility_pareto_concentration"]["summary"]
    fig, ax1 = plt.subplots(figsize=(11, 6))
    _apply_mpl_theme(fig, ax1)
    ax1.bar(
        pareto["rank"],
        pareto["total_mmbtu"] / 1e6,
        color=THEME["blue"],
        width=1.0,
        alpha=0.85,
        label="Facility Consumption (Million MMBtu)",
    )
    ax1.set_xlabel("Facility Rank (Sorted Highest to Lowest Consumption)", fontweight="bold")
    ax1.set_ylabel("Facility Consumption (Million MMBtu)", color=THEME["accent"], fontweight="bold")

    ax2 = ax1.twinx()
    ax2.plot(
        pareto["rank"],
        pareto["cumulative_energy_pct"],
        color=THEME["amber"],
        linewidth=2.3,
        label="Cumulative Share (%)",
    )
    ax2.axhline(80.0, color=THEME["red"], linestyle="--", linewidth=1.4, label="80% Threshold")
    ax2.axvline(
        p_summary["facilities_accounting_for_80pct_energy"],
        color=THEME["green"],
        linestyle=":",
        linewidth=1.8,
        label=f"{p_summary['facilities_accounting_for_80pct_energy']} Facilities = 80% ({p_summary['pct_of_facilities_for_80pct_energy']}%)",
    )
    ax2.set_ylabel("Cumulative Energy Share (%)", color=THEME["amber"], fontweight="bold")
    ax2.tick_params(colors=THEME["amber"])
    ax2.set_ylim(0, 105)
    ax1.set_title(
        f"Pareto Concentration of Industrial Thermal Energy (Gini = {p_summary['gini_coefficient']:.3f})",
        fontsize=12.5,
        fontweight="bold",
        color=THEME["text"],
        pad=12,
    )
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(
        lines1 + lines2,
        labels1 + labels2,
        loc="center right",
        facecolor=THEME["panel"],
        edgecolor=THEME["grid"],
        labelcolor=THEME["text"],
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "12_facility_pareto_chart.png", dpi=dpi))

    # 13. Temporal Trend Chart (Monthly Line + Annual Fuel Category Stacked Bar)
    by_month = temp_res["by_month"]
    fuel_yr = temp_res["fuel_trends_yearly"]
    fig, (ax_top, ax_bot) = plt.subplots(
        2, 1, figsize=(12, 8.5), gridspec_kw={"height_ratios": [1.2, 1]}
    )
    _apply_mpl_theme(fig, ax_top)
    _apply_mpl_theme(fig, ax_bot)

    ax_top.plot(
        by_month["reporting_date"],
        by_month["total_mmbtu"] / 1e6,
        color=THEME["accent"],
        linewidth=2.2,
        marker="o",
        markersize=4,
    )
    ax_top.fill_between(
        by_month["reporting_date"],
        by_month["total_mmbtu"] / 1e6,
        color=THEME["accent"],
        alpha=0.15,
    )
    ax_top.set_ylabel("Monthly Energy (Million MMBtu)", fontweight="bold")
    ax_top.set_title(
        "Monthly Industrial Thermal Energy Trend (Jan 2022 – Dec 2024)",
        fontsize=12,
        fontweight="bold",
        pad=10,
    )

    piv_yr = (
        fuel_yr.pivot(index="reporting_year", columns="fuel_category", values="total_mmbtu").fillna(
            0
        )
        / 1e6
    )
    piv_yr.plot(
        kind="bar", stacked=True, ax=ax_bot, color=PALETTE[: len(piv_yr.columns)], width=0.55
    )
    ax_bot.set_ylim(0, float(piv_yr.sum(axis=1).max()) * 1.28)
    ax_bot.set_xlabel("Reporting Year", fontweight="bold")
    ax_bot.set_ylabel("Annual Energy (Million MMBtu)", fontweight="bold")
    ax_bot.set_title(
        "Annual Thermal Energy Mix by Fuel Category (2022–2024)", fontsize=11.5, fontweight="bold"
    )
    ax_bot.tick_params(axis="x", rotation=0)
    ax_bot.legend(
        loc="upper right",
        ncol=3,
        facecolor=THEME["panel"],
        edgecolor=THEME["grid"],
        labelcolor=THEME["text"],
        fontsize=8.2,
    )
    _add_footer(fig, source_note)
    static_files.append(_save_fig(fig, cdir / "13_temporal_trends_monthly_yearly.png", dpi=dpi))

    # Interactive Temporal HTML Chart
    fig_time = px.line(
        by_month,
        x="reporting_date",
        y="total_mmbtu",
        hover_data={"total_gwh_t": ":,.1f", "facility_count": True},
        markers=True,
        title="CombustionIQ — Monthly Industrial Thermal Energy Consumption (2022–2024)",
        labels={"reporting_date": "Reporting Month", "total_mmbtu": "Thermal Energy (MMBtu)"},
    )
    fig_time.update_traces(line_color=THEME["accent"], marker_color=THEME["green"])
    fig_time.update_layout(
        paper_bgcolor=THEME["bg"],
        plot_bgcolor=THEME["panel"],
        font_color=THEME["text"],
    )
    time_html = idir / "13_temporal_trends_interactive.html"
    fig_time.write_html(str(time_html), include_plotlyjs="cdn")
    interactive_files.append(time_html)

    # Interactive Fuel vs Application Heatmap HTML
    fig_heat = px.imshow(
        f_vs_a,
        text_auto=".1f",
        aspect="auto",
        color_continuous_scale="Tealgrn",
        title="CombustionIQ — Fuel Category vs. Industrial Application (Million MMBtu, 2022–2024)",
        labels=dict(x="Industrial Application", y="Fuel Category", color="Million MMBtu"),
    )
    fig_heat.update_layout(
        paper_bgcolor=THEME["bg"],
        plot_bgcolor=THEME["panel"],
        font_color=THEME["text"],
    )
    heat_html = idir / "08_fuel_vs_application_interactive.html"
    fig_heat.write_html(str(heat_html), include_plotlyjs="cdn")
    interactive_files.append(heat_html)

    return {"static_charts": static_files, "interactive_charts": interactive_files}
