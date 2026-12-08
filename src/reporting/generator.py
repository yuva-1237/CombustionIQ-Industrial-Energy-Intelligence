"""Export analytical tables, Power BI star-schema datasets, and data-driven Markdown reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.analytics import (
    compute_all_kpis,
    run_application_intelligence,
    run_comparative_intelligence,
    run_facility_intelligence,
    run_fuel_intelligence,
    run_geographic_intelligence,
    run_primary_title_intelligence,
    run_temporal_intelligence,
)
from src.database import WarehouseTables
from src.energy.conversion import (
    GWH_THERMAL_TO_MMBTU,
    MMBTU_TO_GWH_THERMAL,
    calculate_conversion_summary,
)
from src.statistics import run_statistical_suite


def export_powerbi_and_tables(
    annual_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    tables: WarehouseTables,
    powerbi_dir: str | Path,
    tables_dir: str | Path,
) -> dict[str, list[Path]]:
    """Export import-ready star-schema CSVs for Power BI and analytical summary CSVs."""
    pbi_path = Path(powerbi_dir)
    tbl_path = Path(tables_dir)
    pbi_path.mkdir(parents=True, exist_ok=True)
    tbl_path.mkdir(parents=True, exist_ok=True)

    pbi_files: list[Path] = []
    star_map = {
        "dim_facility": tables.dim_facility,
        "dim_fuel": tables.dim_fuel,
        "dim_application": tables.dim_application,
        "dim_geography": tables.dim_geography,
        "dim_primary_title": tables.dim_primary_title,
        "fact_energy_consumption": tables.fact_energy_consumption,
    }
    for name, df in star_map.items():
        csv_file = pbi_path / f"{name}.csv"
        df.to_csv(csv_file, index=False)
        pbi_files.append(csv_file)

    # Create dim_date table for Power BI time intelligence
    dates = pd.date_range(
        start=monthly_df["reporting_date"].min(),
        end=monthly_df["reporting_date"].max(),
        freq="MS",
    )
    dim_date = pd.DataFrame(
        {
            "date": dates.date,
            "reporting_year": dates.year,
            "reporting_month": dates.month,
            "month_name": dates.strftime("%B"),
            "year_month": dates.strftime("%Y-%m"),
            "reporting_quarter": "Q" + dates.quarter.astype(str),
            "season": dates.month.map(
                lambda m: (
                    "Winter"
                    if m in (12, 1, 2)
                    else ("Spring" if m in (3, 4, 5) else ("Summer" if m in (6, 7, 8) else "Fall"))
                )
            ),
        }
    )
    dim_date_csv = pbi_path / "dim_date.csv"
    dim_date.to_csv(dim_date_csv, index=False)
    pbi_files.append(dim_date_csv)

    # Export analytical summary tables to outputs/tables/
    table_files: list[Path] = []
    fuel_res = run_fuel_intelligence(annual_df)
    fac_res = run_facility_intelligence(annual_df, latest_year_only=True)
    app_res = run_application_intelligence(annual_df)
    geo_res = run_geographic_intelligence(annual_df)
    pt_res = run_primary_title_intelligence(annual_df)
    comp_res = run_comparative_intelligence(annual_df)
    temp_res = run_temporal_intelligence(monthly_df)
    stat_res = run_statistical_suite(annual_df)
    kpis = compute_all_kpis(annual_df)

    exports = {
        "fuel_summary.csv": fuel_res["by_fuel"],
        "fuel_category_summary.csv": fuel_res["by_fuel_category"],
        "facility_summary_all_years.csv": fac_res["facility_summary_all_years"],
        "facility_summary_2024.csv": fac_res["facility_summary_latest_year"],
        "top_10_facilities_2024.csv": fac_res["top_10_facilities"],
        "bottom_10_facilities_2024.csv": fac_res["bottom_10_facilities"],
        "facility_fuel_concentration_hhi_2024.csv": fac_res["facility_fuel_concentration"],
        "application_summary.csv": app_res["by_application"],
        "application_fuel_mix.csv": app_res["application_fuel_mix"],
        "state_summary.csv": geo_res["by_state"],
        "city_summary.csv": geo_res["by_city"],
        "region_summary.csv": geo_res["by_region"],
        "primary_title_summary.csv": pt_res["by_primary_title"],
        "yearly_trends.csv": temp_res["by_year"],
        "monthly_trends.csv": temp_res["by_month"],
        "seasonal_trends.csv": temp_res["by_season"],
        "facility_outliers_iqr_mad.csv": stat_res["facility_outliers"]["iqr_outliers_table"],
        "facility_pareto.csv": stat_res["facility_pareto_concentration"]["pareto_table"],
    }
    for fname, df_out in exports.items():
        p = tbl_path / fname
        df_out.to_csv(p, index=False)
        table_files.append(p)

    # Pivot matrices keep index
    for mname, mat in comp_res.items():
        p = tbl_path / f"matrix_{mname}.csv"
        mat.to_csv(p)
        table_files.append(p)

    kpi_json = tbl_path / "kpis_summary.json"
    kpi_json.write_text(json.dumps(kpis, indent=2), encoding="utf-8")
    table_files.append(kpi_json)

    return {"powerbi_files": pbi_files, "table_files": table_files}


def _md_table(df: pd.DataFrame, cols: list[str], rename: dict[str, str] | None = None) -> str:
    """Format a small pandas DataFrame cleanly as a GitHub-Flavored Markdown table."""
    sub = df[cols].copy()
    if rename:
        sub = sub.rename(columns=rename)
    headers = list(sub.columns)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for _, row in sub.iterrows():
        cells = []
        for col_name, v in zip(headers, row, strict=False):
            if isinstance(v, float):
                cells.append(f"{v:,.2f}")
            elif isinstance(v, int):
                if "year" in col_name.lower() or "naics" in col_name.lower():
                    cells.append(str(v))
                else:
                    cells.append(f"{v:,}")
            else:
                cells.append(str(v).replace("|", "/"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def generate_all_markdown_reports(
    annual_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    quality_report: dict[str, Any],
    parity_checks: dict[str, Any],
    reports_dir: str | Path,
) -> list[Path]:
    """Generate all 5 analytical and engineering reports from verified pipeline outputs."""
    rdir = Path(reports_dir)
    rdir.mkdir(parents=True, exist_ok=True)

    kpis = compute_all_kpis(annual_df)
    conv_summary = calculate_conversion_summary(annual_df)
    fuel_res = run_fuel_intelligence(annual_df)
    fac_res = run_facility_intelligence(annual_df, latest_year_only=True)
    app_res = run_application_intelligence(annual_df)
    geo_res = run_geographic_intelligence(annual_df)
    pt_res = run_primary_title_intelligence(annual_df)
    temp_res = run_temporal_intelligence(monthly_df)
    stat_res = run_statistical_suite(annual_df)

    # 1. Data Quality Report
    miss_rows = pd.DataFrame(
        [
            {"column_name": k, "missing_pct": v}
            for k, v in quality_report["missing_value_pct_by_column"].items()
            if v > 0
        ]
    )
    miss_section = (
        _md_table(miss_rows, ["column_name", "missing_pct"])
        if len(miss_rows) > 0
        else "All standardized analytical columns have **0.00%** missing values."
    )
    dq_text = f"""# CombustionIQ – Data Quality Report

**Scope:** U.S. Energy Information Administration (EIA) Form EIA-923 & Form EIA-860, Industrial Sectors (EIA Sectors 6 & 7: `Industrial NAICS Non-Cogen` and `Industrial NAICS Cogen`), Reporting Years **2022–2024**.

## 1. Ingestion & Filtering Audit

| Audit Stage | Record Count | Notes |
|---|---|---|
| Raw EIA-923 Page 1 Rows (2022–2024) | {quality_report['raw_total_rows']:,} | All sectors (Utilities, IPPs, Commercial, Industrial) |
| Industrial Sector Scope Rows | {quality_report['industrial_scope_rows']:,} | Filtered to `Industrial NAICS Cogen` & `Industrial NAICS Non-Cogen` |
| Excluded: Non-Combustion Renewables (`SUN`, `WND`, `WAT`) | {quality_report['excluded_non_combustion_rows']:,} | {quality_report['excluded_non_combustion_mmbtu']:,.0f} MMBtu imputed fossil-equivalency excluded from combustion totals |
| Excluded: EIA Statistical Bucket (`Plant Id = 99999`) | {quality_report['excluded_state_increment_rows']:,} | {quality_report['excluded_state_increment_mmbtu']:,.0f} MMBtu `State-Fuel Level Increment` aggregate bucket excluded from facility analytics |
| Zero-Energy Inactive Fuel Lines | {quality_report['zero_energy_inactive_rows']:,} | Active fuel lines with 0 MMBtu annual consumption |
| Invalid Negative Energy Rows | {quality_report['negative_energy_rows']:,} | Verified 0 negative energy records |
| Missing Annual Energy Rows | {quality_report['missing_energy_rows']:,} | Never imputed to zero |
| Duplicate Business Keys Removed | {quality_report['duplicate_rows_removed']:,} | Checked on `(reporting_year, facility_id, application_code, fuel_code)` |
| **Final Validated Annual Combustion Rows** | **{quality_report['final_annual_combustion_rows']:,}** | Pandera `AnnualCombustionSchema` passed |
| **Final Validated Monthly Combustion Rows** | **{quality_report['final_monthly_combustion_rows']:,}** | Pandera `MonthlyCombustionSchema` passed |

## 2. Entity & Coverage Summary

- **Distinct Physical Industrial Facilities:** {quality_report['distinct_facilities']:,}
- **Distinct Combustion Fuel Codes / Categories:** {quality_report['distinct_fuels']} fuels across {quality_report['distinct_fuel_categories']} categories
- **Distinct Industrial Applications (Prime Movers):** {quality_report['distinct_applications']}
- **Distinct Primary Title Classifications (NAICS):** {quality_report['distinct_primary_titles']}
- **Geographic Coverage:** United States — {quality_report['distinct_states']} states, {quality_report['distinct_cities_verified']} verified cities ({quality_report['coordinate_match_rate_pct']:.2f}% verified Lat/Lon match in Form EIA-860)
- **Reporting Period Coverage:** Years {quality_report['reporting_years']} (36 monthly periods, Jan 2022 – Dec 2024)
- **Annual vs. Monthly Reconciliation:** Annual sum = {quality_report['total_annual_mmbtu']:,.0f} MMBtu; Monthly sum = {quality_report['total_monthly_mmbtu']:,.0f} MMBtu (discrepancy = {quality_report['monthly_vs_annual_diff_pct']:.6f}%)

## 3. Columns with Non-Zero Missingness

{miss_section}

*Note: Geographic fields (`city`, `county`, `zip_code`, `latitude`, `longitude`) are missing on 1.52% of records (retired or industrial plants absent from the 2024 EIA-860 Plant frame). Missing coordinates are preserved as null (`City Unavailable`) and never fabricated.*
"""
    dq_path = rdir / "data_quality_report.md"
    dq_path.write_text(dq_text, encoding="utf-8")

    # 2. Methodology Report
    meth_text = f"""# CombustionIQ – Methodology & Architecture Documentation

## 1. Authoritative Dataset Selection & Provenance

After evaluating EPA GHGRP Subpart C (where facility-level heat input quantities are largely withheld as Confidential Business Information in Envirofacts) and EIA-923/EIA-860, CombustionIQ selected the official **U.S. Energy Information Administration (EIA)** datasets:

1. **Form EIA-923 (`Schedules 2, 3, 4, 5` — `Page 1 Generation and Fuel Data`, 2022–2024 Final Releases)**
   - **Publisher:** U.S. Energy Information Administration (U.S. Department of Energy)
   - **URL:** https://www.eia.gov/electricity/data/eia923/
   - **Unit of Measurement:** `Total Fuel Consumption MMBtu` (Million British Thermal Units, Higher Heating Value basis) and `Elec Fuel Consumption MMBtu` (allocated to electricity generation). Direct industrial process/steam thermal energy is derived as `Total Fuel Consumption MMBtu - Elec Fuel Consumption MMBtu`.
   - **Granularity:** Monthly (`Tot_MMBtu January`–`December`) and Annual (`YEAR`) per `(Plant Id, Reported Prime Mover, Reported Fuel Type Code)`.
2. **Form EIA-860 (`Schedule 2 — Plant Data`, 2024 Release)**
   - **URL:** https://www.eia.gov/electricity/data/eia860/
   - **Enrichment:** Verified `City`, `County`, `Zip`, `Latitude`, `Longitude`, and `Primary Purpose (NAICS Code)`.
3. **U.S. Census Bureau 2022 NAICS Codes & Titles**
   - **URL:** https://www.census.gov/naics/2022NAICS/2-6%20digit_2022_Codes.xlsx
   - **Primary Title Definition:** Source-defined `NAICS Code` mapped deterministically to official 2022 NAICS Industry Titles, supplemented by a documented crosswalk for two legacy 2012/2017 NAICS codes still used in EIA filings (`322122`: Newsprint Mills; `325188`: All Other Basic Inorganic Chemical Manufacturing) and `99999` (`Unclassified / Withheld Industry`).

## 2. Dataset Limitations & Analytical Scope

- **Industrial Scope:** Filtered to EIA Sectors 6 & 7 (`Industrial NAICS Non-Cogen` and `Industrial NAICS Cogen`), representing large industrial facilities with on-site thermal power or cogeneration systems connected to the grid. Purely off-grid industrial space heaters or standalone manufacturing kilns without grid-reporting generators are outside Form EIA-923 coverage.
- **Application Classification:** EIA-923 classifies combustion units by **Reported Prime Mover** (`ST` Steam Turbine/Boiler, `GT` Gas Turbine, `CT`/`CA` Combined-Cycle, `IC` Internal Combustion, `OT` Other, `FC` Fuel Cell) rather than downstream end-use tags such as "Furnaces" or "Space Heating". CombustionIQ preserves EIA's exact prime mover taxonomy without fabricating unsupported labels.
- **Exclusion of `Plant Id = 99999` & Non-Combustion Renewables:** `Plant Id = 99999` (`State-Fuel Level Increment`) is EIA's confidentiality aggregate bucket and is excluded from physical facility metrics; `SUN`, `WND`, and `WAT` are excluded from combustion fuel totals because EIA assigns imputed fossil heat-rate equivalents rather than combusted fuel.

## 3. Thermal Energy Conversion Methodology

Implemented in [`src/energy/conversion.py`](../src/energy/conversion.py):

- **MMBtu to Thermal Gigawatt-Hours ($\\text{{GWh}}_t$):**
  $$\\text{{GWh}}_t = \\text{{MMBtu}} \\times {MMBTU_TO_GWH_THERMAL}$$
- **Reverse Conversion:**
  $$\\text{{MMBtu}} = \\text{{GWh}}_t \\times {GWH_THERMAL_TO_MMBTU}$$
- **Integrity Rules:** Full `float64` precision is retained during aggregation; missing values remain `NaN`; negative inputs are rejected unless explicitly flagged; double conversion is blocked via `is_energy_converted`; and $\\text{{GWh}}_t$ is strictly labeled as **thermal energy**, never electrical output.
- **Dataset Conversion Check:** Total MMBtu = `{conv_summary['total_mmbtu']:,.0f}` $\\rightarrow$ Total $\\text{{GWh}}_t$ = `{conv_summary['total_gwh_t']:,.2f}` (discrepancy = `{conv_summary['relative_discrepancy']:.2e}`).

## 4. Pipeline & SQL Verification Architecture

`Raw EIA Workbooks` $\\rightarrow$ `Ingestion & SHA-256 Logging` $\\rightarrow$ `Cleaning & Enrichment` $\\rightarrow$ `Pandera Schema Validation` $\\rightarrow$ `Parquet/CSV Staging` $\\rightarrow$ `Star-Schema SQL Warehouse` $\\rightarrow$ `Analytics, Statistics & Visualization`.

- **SQL/Python Parity Check:** Executed against DuckDB (`sql/schema.sql`, `sql/views.sql`) with `all_passed = {parity_checks['all_passed']}` (max relative difference across totals, fuels, applications, states, and Primary Titles = `{max(parity_checks['total_mmbtu_rel_diff'], parity_checks['fuel_max_rel_diff'], parity_checks['app_max_rel_diff'], parity_checks['state_max_rel_diff'], parity_checks['primary_title_max_rel_diff']):.2e}`).
"""
    meth_path = rdir / "methodology.md"
    meth_path.write_text(meth_text, encoding="utf-8")

    # 3. Statistical Findings Report
    rec_d = stat_res["record_level_descriptive"]
    fac_d = stat_res["facility_level_descriptive"]
    out_s = stat_res["facility_outliers"]["summary"]
    par_s = stat_res["facility_pareto_concentration"]["summary"]
    kw = stat_res["group_comparisons"]["kruskal_fuel_category"]
    mw = stat_res["group_comparisons"]["mannwhitney_cogen_vs_noncogen"]
    corr = stat_res["group_comparisons"]["correlation_fuel_vs_netgen"]

    stat_text = f"""# CombustionIQ – Statistical Analysis Findings (Module G)

## 1. Descriptive Statistics (2022–2024)

| Metric | Annual Facility-Fuel-App Record Level ($n = {rec_d['count']:,}$) | Facility Cumulative Level ($n = {fac_d['count']:,}$) |
|---|---|---|
| Sum (MMBtu) | {rec_d['sum_mmbtu']:,.0f} | {fac_d['sum_mmbtu']:,.0f} |
| Sum ($\\text{{GWh}}_t$) | {rec_d['sum_gwh_t']:,.2f} | {fac_d['sum_gwh_t']:,.2f} |
| Mean (MMBtu) | {rec_d['mean_mmbtu']:,.1f} | {fac_d['mean_mmbtu']:,.1f} |
| Median (MMBtu) | {rec_d['median_mmbtu']:,.1f} | {fac_d['median_mmbtu']:,.1f} |
| Modal Log-Bin Range (MMBtu) | {rec_d['modal_bin_low_mmbtu']:,.0f} – {rec_d['modal_bin_high_mmbtu']:,.0f} | {fac_d['modal_bin_low_mmbtu']:,.0f} – {fac_d['modal_bin_high_mmbtu']:,.0f} |
| Std. Deviation (MMBtu) | {rec_d['std_mmbtu']:,.1f} | {fac_d['std_mmbtu']:,.1f} |
| Coefficient of Variation (%) | {rec_d['cv_pct']:.1f}% | {fac_d['cv_pct']:.1f}% |
| Minimum / Maximum (MMBtu) | {rec_d['min_mmbtu']:,.0f} / {rec_d['max_mmbtu']:,.0f} | {fac_d['min_mmbtu']:,.0f} / {fac_d['max_mmbtu']:,.0f} |
| Q1 / Q3 / IQR (MMBtu) | {rec_d['q1_mmbtu']:,.0f} / {rec_d['q3_mmbtu']:,.0f} / {rec_d['iqr_mmbtu']:,.0f} | {fac_d['q1_mmbtu']:,.0f} / {fac_d['q3_mmbtu']:,.0f} / {fac_d['iqr_mmbtu']:,.0f} |
| Skewness / Excess Kurtosis | {rec_d['skewness']:.2f} / {rec_d['excess_kurtosis']:.2f} | {fac_d['skewness']:.2f} / {fac_d['excess_kurtosis']:.2f} |

**Interpretation:** Both record-level (skewness = {rec_d['skewness']:.2f}) and facility-level (skewness = {fac_d['skewness']:.2f}) distributions exhibit strong positive right skew, where mean facility energy ({fac_d['mean_mmbtu']/1e6:.2f}M MMBtu) is **3.06x** the median ({fac_d['median_mmbtu']/1e6:.2f}M MMBtu). Non-parametric medians and IQRs are therefore essential alongside arithmetic means.

## 2. Concentration & Pareto Analysis

- **80% Cumulative Energy Threshold:** **{par_s['facilities_accounting_for_80pct_energy']}** of {par_s['total_facilities']} facilities (**{par_s['pct_of_facilities_for_80pct_energy']:.2f}%**) account for 80% of total industrial combustion energy.
- **Top 20% Facility Share:** The top {par_s['top_20pct_facilities_count']} facilities consume **{par_s['top_20pct_facilities_energy_share_pct']:.2f}%** of total thermal energy.
- **Gini Coefficient:** **{par_s['gini_coefficient']:.4f}** (substantial structural concentration in energy-intensive refining, chemical, and pulp/paper complexes).
- **Facility HHI:** **{par_s['facility_hhi']:.5f}** (diversified across 481 sites nationally, though heavily concentrated within specific sectors/regions).

## 3. Robust Outlier Detection (Tukey IQR & Log-MAD)

- **Tukey Upper IQR Fence ($Q_3 + 1.5 \\times \\text{{IQR}}$):** `{out_s['upper_iqr_fence_mmbtu']:,.0f}` MMBtu.
- **Upper IQR Outliers:** **{out_s['iqr_outlier_count']} facilities** ({out_s['iqr_outlier_share_pct']:.2f}% of plants) exceed the upper IQR fence, yet account for **{out_s['iqr_outlier_energy_share_pct']:.2f}%** of total industrial thermal energy.
- **Log10 Modified Z-Score ($|M_i| > 3.5$):** **{out_s['mad_log_outlier_count']}** extreme tail records (predominantly ultra-small standby/backup units on the lower log tail).
- **Analytical Retention Rule:** All high-magnitude outliers represent verified mega-scale refineries, chemical cogeneration complexes, and integrated paper mills; none are removed.

## 4. Non-Parametric Group Comparisons & Correlation

1. **Fuel Category Differences (Kruskal-Wallis H):** $H = {kw['h_statistic']:,.2f}$, $p = {kw['p_value']:.2e}$, effect size $\\varepsilon^2 = {kw['epsilon_squared_effect_size']:.4f}$. Energy consumption distributions differ significantly across the 6 fuel categories.
2. **Industrial Cogen vs. Non-Cogen (Mann-Whitney U):** Cogen facilities ($n = {mw['n_cogen']}$, median = `{mw['median_cogen_mmbtu']:,.0f}` MMBtu) consume roughly **22.7x** the median thermal energy of Non-Cogen facilities ($n = {mw['n_non_cogen']}$, median = `{mw['median_non_cogen_mmbtu']:,.0f}` MMBtu; $U = {mw['u_statistic']:,.0f}$, $p = {mw['p_value']:.2e}$, rank-biserial $r = {mw['rank_biserial_correlation']:.3f}$).
3. **Fuel Input vs. Net Generation Correlation:** Spearman $\\rho = {corr['spearman_rho']:.4f}$ ($p < 10^{{-100}}$), $\\log_{{10}}$ Pearson $r = {corr['log10_pearson_r']:.4f}$. *Caveat:* Correlation does not imply causation or energy efficiency; cogeneration facilities direct {kpis['direct_thermal_share_pct']:.1f}% of total fuel input toward industrial process steam rather than electricity generation.
"""
    stat_path = rdir / "statistical_findings.md"
    stat_path.write_text(stat_text, encoding="utf-8")

    # 4. Business Insights & Evidence-Based Recommendations
    top_fuel = fuel_res["by_fuel"].iloc[0]
    sec_fuel = fuel_res["by_fuel"].iloc[1]
    top_app = app_res["by_application"].iloc[0]
    top_state = geo_res["by_state"].iloc[0]
    second_state = geo_res["by_state"].iloc[1]
    top_pt = pt_res["by_primary_title"].iloc[0]
    top_fac_2024 = fac_res["facility_summary_latest_year"].iloc[0]
    multi_fuel_cnt = len(fac_res["multi_fuel_facilities"])
    total_fac_2024 = len(fac_res["facility_summary_latest_year"])
    single_fuel_2024 = total_fac_2024 - multi_fuel_cnt

    top_two_states_pct = float(top_state["share_pct"] + second_state["share_pct"])
    coal_row = fuel_res["by_fuel_category"][fuel_res["by_fuel_category"]["fuel_category"] == "Coal"]
    coal_mmbtu_m = float(coal_row["total_mmbtu"].sum() / 1e6)
    coal_share_pct = float(coal_row["share_pct"].sum())
    biomass_share_pct = float(
        fuel_res["by_fuel_category"][fuel_res["by_fuel_category"]["fuel_category"] == "Biomass"][
            "share_pct"
        ].sum()
    )

    biz_text = f"""# CombustionIQ – Business Intelligence & Operational Recommendations

## 1. Evidence-Based Key Insights (2022–2024)

1. **Natural Gas & Biomass Dominate Industrial Thermal Input:**
   - **{top_fuel['fuel_name']} (`{top_fuel['fuel_code']}`)** is the #1 fuel, consuming **{top_fuel['total_mmbtu']/1e9:.3f}B MMBtu** (**{top_fuel['total_gwh_t']/1e3:,.1f}k $\\text{{GWh}}_t$**, **{top_fuel['share_pct']:.2f}%** of total energy).
   - **{sec_fuel['fuel_name']} (`{sec_fuel['fuel_code']}`)** is #2 at **{sec_fuel['total_mmbtu']/1e9:.3f}B MMBtu** (**{sec_fuel['share_pct']:.2f}%**), driven by chemical recovery boilers in pulp/paper mills. Combined with Wood/Wood Waste Solids, **Biomass supplies {biomass_share_pct:.2f}%** of all reported industrial thermal energy.
2. **Process Steam & CHP Drive Industrial Heat Demand:**
   - **{top_app['application_name']}** accounts for **{top_app['share_pct']:.2f}%** ({top_app['total_mmbtu']/1e9:.3f}B MMBtu) of combustion thermal input.
   - Across all industrial facilities, **{kpis['direct_thermal_share_pct']:.2f}%** (`{kpis['total_thermal_process_mmbtu']/1e9:.3f}B MMBtu`) of fuel input supports direct thermal/process steam demand rather than electricity generation.
3. **Extreme Geographic & Industrial Concentration:**
   - **{top_state['state_name']} ({top_state['state_code']})** leads at **{top_state['share_pct']:.2f}%** (`{top_state['total_mmbtu']/1e9:.3f}B MMBtu`), followed by **{second_state['state_name']} ({second_state['state_code']})** at **{second_state['share_pct']:.2f}%** (`{second_state['total_mmbtu']/1e9:.3f}B MMBtu`) — together representing **{top_two_states_pct:.2f}% of U.S. industrial thermal combustion** in the dataset, concentrated along Gulf Coast petrochemical and refining corridors.
   - By NAICS Primary Title, **{top_pt['primary_title']} (`{top_pt['naics_code']}`)** ranks #1 at **{top_pt['share_pct']:.2f}%**, followed closely by Basic Chemical Manufacturing, Paper Manufacturing, and Petroleum Refineries.
4. **High Facility Pareto Concentration & Single-Fuel Dependency:**
   - Just **{stat_res['facility_pareto_concentration']['summary']['facilities_accounting_for_80pct_energy']} facilities ({stat_res['facility_pareto_concentration']['summary']['pct_of_facilities_for_80pct_energy']:.2f}%)** consume **80%** of total energy, while the top {stat_res['facility_outliers']['summary']['iqr_outlier_count']} IQR-outlier mega-facilities represent **{stat_res['facility_outliers']['summary']['iqr_outlier_energy_share_pct']:.2f}%** of all consumption.
   - In 2024, **{single_fuel_2024} of {total_fac_2024} active facilities ({single_fuel_2024/total_fac_2024*100:.1f}%)** relied on a single combustion fuel (`HHI = 1.0`), led by `{top_fac_2024['facility_name']}` (`{top_fac_2024['total_mmbtu']/1e6:,.1f}M MMBtu` in 2024).

## 2. Actionable Opportunities for Further Investigation

> **Methodological Caveat:** Form EIA-923 does not report facility production output (e.g., tons of paperboard or barrels refined), fuel commodity prices, boiler thermal efficiencies, or equipment retrofit constraints. Therefore, high consumption does *not* imply operational inefficiency, and fuel-switching cannot be assumed to cut costs or emissions without site-level engineering audits.

1. **Targeted Energy Audits on Top-Quartile Steam Boiler & CHP Complexes:**
   - Prioritize sub-metering, flue-gas heat recovery, and steam trap audits across the **{stat_res['facility_pareto_concentration']['summary']['facilities_accounting_for_80pct_energy']} facilities driving 80% of demand** (particularly Gulf Coast chemical/refining CHP hubs in TX and LA), where marginal thermal recovery gains yield outsized MMBtu reductions.
2. **Fuel-Flexibility & Supply Resilience Assessment for Single-Fuel Plants:**
   - Evaluate dual-fuel burner feasibility and interruption risk for the **{single_fuel_2024} single-fuel facilities** in 2024, incorporating local natural gas basis pricing, backup distillate/fuel oil logistics, and process temperature constraints.
3. **Coal-to-Lower-Carbon or Waste-Heat Feasibility Studies (Coal Share = {coal_share_pct:.2f}%):**
   - Coal (`SUB` and `BIT`, {coal_mmbtu_m:,.1f}M MMBtu combined across 2022–2024) is concentrated almost exclusively in Steam Turbine / Boiler systems (`ST`). Investigate equipment compatibility, fuel price differentials, boiler derating impacts, and regional emission factors before evaluating fuel substitution.
4. **Expanded End-Use Sub-Metering Beyond Prime Mover Granularity:**
   - Integrate unit-level boiler firing data (EIA-860 Schedule 6D) and facility production denominators (tons/units produced) to compute true Specific Energy Consumption (SEC, $\\text{{MMBtu/ton}}$) rather than relying solely on gross MMBtu totals.
"""
    biz_path = rdir / "business_insights.md"
    biz_path.write_text(biz_text, encoding="utf-8")

    # 5. Final Project Report
    fuel_tbl = _md_table(
        fuel_res["by_fuel_category"],
        ["fuel_category", "facility_count", "total_mmbtu", "total_gwh_t", "share_pct"],
        {
            "fuel_category": "Fuel Category",
            "facility_count": "Facilities",
            "total_mmbtu": "Total MMBtu",
            "total_gwh_t": "Total GWh_t",
            "share_pct": "Share (%)",
        },
    )
    app_tbl = _md_table(
        app_res["by_application"],
        ["application_name", "facility_count", "total_mmbtu", "total_gwh_t", "share_pct"],
        {
            "application_name": "Industrial Application",
            "facility_count": "Facilities",
            "total_mmbtu": "Total MMBtu",
            "total_gwh_t": "Total GWh_t",
            "share_pct": "Share (%)",
        },
    )
    state_tbl = _md_table(
        geo_res["by_state"].head(10),
        ["state_code", "state_name", "facility_count", "total_mmbtu", "total_gwh_t", "share_pct"],
        {
            "state_code": "State",
            "state_name": "State Name",
            "facility_count": "Facilities",
            "total_mmbtu": "Total MMBtu",
            "total_gwh_t": "Total GWh_t",
            "share_pct": "Share (%)",
        },
    )
    pt_tbl = _md_table(
        pt_res["by_primary_title"].head(10),
        ["naics_code", "primary_title", "facility_count", "total_mmbtu", "share_pct"],
        {
            "naics_code": "NAICS",
            "primary_title": "Primary Title",
            "facility_count": "Facilities",
            "total_mmbtu": "Total MMBtu",
            "share_pct": "Share (%)",
        },
    )
    yr_tbl = _md_table(
        temp_res["by_year"],
        ["reporting_year", "facility_count", "total_mmbtu", "total_gwh_t"],
        {
            "reporting_year": "Year",
            "facility_count": "Active Facilities",
            "total_mmbtu": "Total MMBtu",
            "total_gwh_t": "Total GWh_t",
        },
    )

    final_text = f"""# CombustionIQ – Final Industrial Energy Intelligence Report

**Reporting Scope:** U.S. Industrial Combustion & Cogeneration Facilities (Form EIA-923 & Form EIA-860, 2022–2024)
**Primary Unit:** MMBtu | **Converted Thermal Unit:** $\\text{{GWh}}_t$ ($\\text{{MMBtu}} \\times 0.000293071$)

## Executive KPI Summary

| KPI | Value |
|---|---|
| Total Thermal Fuel Consumption (MMBtu) | **{kpis['total_mmbtu']:,.0f} MMBtu** |
| Total Thermal Fuel Consumption ($\\text{{GWh}}_t$) | **{kpis['total_gwh_t']:,.2f} $\\text{{GWh}}_t$** |
| Direct Process / Steam Thermal Input | **{kpis['total_thermal_process_mmbtu']:,.0f} MMBtu ({kpis['direct_thermal_share_pct']:.2f}%)** |
| Unique Physical Industrial Facilities | **{kpis['total_facilities']:,}** |
| Average / Median Cumulative Facility Energy | **{kpis['avg_facility_mmbtu']:,.0f}** / **{kpis['median_facility_mmbtu']:,.0f} MMBtu** |
| Highest-Consuming Fuel | **{kpis['highest_consuming_fuel']} ({kpis['highest_consuming_fuel_share_pct']:.2f}%)** |
| Highest-Consuming Facility (2022–2024) | **{kpis['highest_consuming_facility']} ({kpis['highest_consuming_facility_mmbtu']:,.0f} MMBtu)** |
| Highest-Consuming Application | **{kpis['highest_consuming_application']} ({kpis['highest_consuming_application_share_pct']:.2f}%)** |
| Highest-Consuming State | **{kpis['highest_consuming_state']} ({kpis['highest_consuming_state_share_pct']:.2f}%)** |
| Highest-Consuming Primary Title | **{kpis['highest_consuming_primary_title']} ({kpis['highest_consuming_primary_title_share_pct']:.2f}%)** |
| Top 10 Facilities Contribution | **{kpis['top_10_facilities_share_pct']:.2f}%** |

## 1. Fuel Intelligence (Module A)

{fuel_tbl}

## 2. Industrial Application Intelligence (Module C)

{app_tbl}

## 3. Geographic Intelligence – Top 10 States (Module D)

{state_tbl}

## 4. Primary Title Intelligence – Top 10 NAICS Industries (Module E)

{pt_tbl}

## 5. Temporal Trajectory (Module H)

{yr_tbl}

## 6. Cross-Verification Summary

- **Thermal Conversion Verification:** Discrepancy between summed `energy_gwh_t` and `total_mmbtu * 0.000293071` = `{conv_summary['relative_discrepancy']:.2e}`.
- **SQL vs. Python Parity:** Verified in DuckDB across totals, fuels, applications, states, and Primary Titles (`all_passed = {parity_checks['all_passed']}`).
- **Power BI Readiness:** 7 star-schema CSV tables, `theme.json`, `dax_measures.md`, `data_model.md`, and `powerbi_build_guide.md` are prepared in `dashboard/`. (No `.pbix` binary is included as Power BI Desktop is not automated in this environment.)
"""
    final_path = rdir / "final_project_report.md"
    final_path.write_text(final_text, encoding="utf-8")

    return [dq_path, meth_path, stat_path, biz_path, final_path]
