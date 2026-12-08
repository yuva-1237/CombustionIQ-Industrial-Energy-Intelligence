# CombustionIQ – Industrial Energy Intelligence Platform

End-to-end industrial fuel combustion analytics, thermal energy conversion ($\text{MMBtu} \leftrightarrow \text{GWh}_t$), statistical modeling, SQL data warehousing, and Power BI dashboard architecture built on official **U.S. Energy Information Administration (EIA)** industrial facility data (2022–2024).

---

## 1. Project Overview

**CombustionIQ** transforms multi-year industrial fuel combustion filings into audited operational intelligence across **481 unique physical U.S. industrial facilities**, **24 combustion fuels**, **7 prime-mover applications**, **35 NAICS Primary Title industries**, **48 states**, and **36 monthly reporting periods** (Jan 2022 – Dec 2024).

- **Total Validated Thermal Energy (2022–2024):** `8,398,351,778 MMBtu` (`2,461,313.35 GWhₜ`)
- **Direct Process / Steam Thermal Input:** `5,819,320,898 MMBtu` (`69.29%` of total fuel input; remaining `30.71%` allocated to on-site cogeneration electricity)

---

## 2. Problem Statement

Industrial manufacturing and cogeneration complexes consume vast quantities of thermal fuels across heterogeneous units, fuels, and reporting hierarchies. Raw government filings mix physical quantities (`Mcf`, `barrels`, `short tons`), non-combustion renewable imputations (`SUN`, `WND`, `WAT`), statistical state-level confidentiality buckets (`Plant Id = 99999`), and legacy NAICS codes—making direct comparisons across facilities, regions, applications, and thermal units error-prone without a rigorous data engineering and validation pipeline.

---

## 3. Objectives

1. Ingest, clean, deduplicate, and Pandera-validate multi-year industrial combustion records without silent data loss or fabricated values.
2. Build a precision-safe thermal energy conversion engine ($\text{MMBtu} \leftrightarrow \text{GWh}_t$) with double-conversion guards and missing-value preservation.
3. Deliver modular analytical intelligence across Fuel, Facility, Application, Geography, Primary Title, Comparative, Statistical, and Temporal dimensions (Modules A–H).
4. Architect a PostgreSQL-compatible star-schema warehouse (`sql/schema.sql`) and verify exact SQL-vs-Python metric parity (`10^-15` relative precision).
5. Generate publication-grade static PNG charts, interactive Plotly HTML maps/charts, and import-ready Power BI star-schema assets (`dashboard/`).

---

## 4. Authoritative Dataset Source & Selection

| Attribute | Details |
|---|---|
| **Primary Dataset** | Form EIA-923 Power Plant Operations Report (`Schedules 2, 3, 4, 5` — `Page 1 Generation and Fuel Data`, 2022–2024 Final Releases) |
| **Publisher** | U.S. Energy Information Administration (U.S. Department of Energy) |
| **Source URL** | https://www.eia.gov/electricity/data/eia923/ |
| **Geographic Enrichment** | Form EIA-860 (`Schedule 2 — Plant Data`, 2024 Release) — https://www.eia.gov/electricity/data/eia860/ |
| **Primary Title Lookup** | U.S. Census Bureau 2022 NAICS Codes and Titles — https://www.census.gov/naics/2022NAICS/2-6%20digit_2022_Codes.xlsx |
| **Scope Filter** | EIA Sectors 6 & 7 (`Industrial NAICS Non-Cogen` and `Industrial NAICS Cogen`) |
| **Measurement Unit** | `Total Fuel Consumption MMBtu` (Higher Heating Value basis) |
| **Reporting Granularity** | Annual and Monthly (`Tot_MMBtu January`–`December`) |
| **Licensing / Attribution** | U.S. Government Public Domain works (EIA / U.S. Census Bureau) |

*Why EIA-923 over EPA GHGRP Subpart C?* EPA Envirofacts `C_FUEL_LEVEL_INFORMATION` marks individual facility fuel quantities and heat inputs as Confidential Business Information (CBI), yielding null/zero unit-level heat inputs in public API queries. Form EIA-923 provides audited, directly reported monthly and annual `MMBtu` consumption at the facility-prime mover-fuel grain.

---

## 5. Dataset Schema

Staged datasets in `data/processed/` (`industrial_combustion_annual.parquet` — 2,704 rows; `industrial_combustion_monthly.parquet` — 32,448 rows) include:

- **Identifiers & Temporal:** `source_record_id`, `monthly_record_id`, `reporting_year`, `reporting_month`, `reporting_quarter`, `season`, `reporting_date`
- **Facility & Industry:** `facility_id`, `facility_name`, `operator_name`, `sector_name`, `is_chp_facility`, `naics_code`, `primary_title`, `industry_sector_group`
- **Application & Fuel:** `application_code`, `application_name`, `application_group`, `fuel_code`, `fuel_name`, `fuel_category`
- **Geography:** `country`, `census_region_code`, `census_region_name`, `nerc_region_code`, `state_code`, `state_name`, `county`, `city`, `city_display`, `zip_code`, `latitude`, `longitude`, `has_verified_coordinates`
- **Energy Metrics:** `original_energy_value`, `original_energy_unit`, `energy_mmbtu`, `energy_gwh_t`, `elec_fuel_mmbtu`, `thermal_process_mmbtu`, `net_generation_mwh`, `is_energy_converted`

---

## 6. Technology Stack

- **Language:** Python 3.11
- **Data Engineering & Validation:** Pandas, NumPy, PyArrow (Parquet), OpenPyXL, Pandera
- **Statistics:** SciPy (`kruskal`, `mannwhitneyu`, `spearmanr`, `pearsonr`, `skew`, `kurtosis`)
- **Database & SQL:** PostgreSQL DDL (`sql/schema.sql`), SQLAlchemy, psycopg2-binary, DuckDB (local SQL verification engine)
- **Visualization & BI:** Matplotlib, Seaborn, Plotly (interactive HTML), Power BI Desktop blueprint (`theme.json`, DAX, star-schema CSVs)
- **QA & Tooling:** Pytest, Ruff, Black, Jupyter (`nbformat`)

---

## 7. System Architecture & Repository Structure

```text
CombustionIQ/
├── config/settings.yaml            # Centralized paths, conversion factors, theme palette
├── data/
│   ├── raw/                        # Downloaded EIA-923 (2022–2024) & EIA-860 archives
│   ├── interim/                    # Cached Parquet staging from Excel sources
│   ├── processed/                  # Validated annual/monthly Parquet, CSV & DuckDB warehouse
│   ├── sample/                     # 50-row real-data sample (industrial_combustion_sample.csv)
│   └── external/                   # Official U.S. Census 2022 NAICS workbook
├── src/
│   ├── config.py                   # Root-relative configuration & .env loader
│   ├── ingestion/loader.py         # Multi-format ingestion + SHA-256 provenance logging
│   ├── cleaning/cleaner.py         # Industrial filtering, standardization, enrichment & DQ audit
│   ├── validation/schemas.py       # Pandera AnnualCombustionSchema & MonthlyCombustionSchema
│   ├── energy/conversion.py        # Precision MMBtu <-> GWh_t conversion & double-conversion guard
│   ├── analytics/core.py           # Modules A–F, H & 20 KPIs
│   ├── statistics/analysis.py      # Module G: descriptive, IQR/MAD outliers, Pareto, non-parametric tests
│   ├── database/warehouse.py       # Star-schema builder, PostgreSQL/DuckDB loader & parity verifier
│   ├── visualization/charts.py     # 13 static PNG charts + 3 interactive HTML visualizations
│   └── reporting/generator.py      # Automated Markdown report & Power BI CSV exporter
├── sql/                            # schema.sql, indexes.sql, views.sql, analytical_queries.sql, seed_or_load.sql
├── dashboard/                      # theme.json, dax_measures.md, data_model.md, powerbi_build_guide.md, powerbi_data/
├── notebooks/                      # 01_data_exploration.ipynb .. 09_statistical_analysis.ipynb
├── reports/                        # data_quality_report.md, methodology.md, statistical_findings.md, business_insights.md, final_project_report.md
├── outputs/                        # charts/ (13 PNGs), tables/ (25 CSV/JSON files), interactive/ (3 HTMLs)
├── scripts/                        # download_data.py, run_pipeline.py, load_database.py, generate_reports.py
└── tests/                          # test_conversion.py, test_cleaning.py, test_validation.py, test_analytics.py, test_database.py
```

---

## 8. Data Engineering Workflow

`Raw EIA Excel/ZIP` $\rightarrow$ `Ingestion & SHA-256 Checksum` $\rightarrow$ `Industrial Scope Filter (Sectors 6 & 7)` $\rightarrow$ `Exclusion Audit (SUN/WND/WAT & Plant Id 99999)` $\rightarrow$ `EIA-860 Geo & Census NAICS Enrichment` $\rightarrow$ `MMBtu -> GWhₜ Conversion` $\rightarrow$ `Pandera Schema Validation` $\rightarrow$ `Parquet/CSV Staging` $\rightarrow$ `SQL Star Schema` $\rightarrow$ `Analytics, Charts & Reports`.

See [reports/data_quality_report.md](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/reports/data_quality_report.md) and [reports/methodology.md](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/reports/methodology.md) for complete audit tables.

---

## 9. Thermal Energy Conversion Methodology

Implemented in [`src/energy/conversion.py`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/src/energy/conversion.py):

- **Forward:** $\text{GWh}_t = \text{MMBtu} \times 0.000293071$ (Example: `100,000 MMBtu` = `29.3071 GWhₜ`)
- **Reverse:** $\text{MMBtu} = \text{GWh}_t \times 3412.142$
- **Safeguards:** Preserves `float64` precision; keeps `NaN` missing values as `NaN` (never coerces to 0); rejects negative inputs unless explicitly allowed; prevents double conversion via `is_energy_converted`; distinguishes thermal $\text{GWh}_t$ from electrical generation.

---

## 10. Analytical Modules & KPI Definitions

- **Module A – Fuel Intelligence:** Fuel & category shares, application/regional dependencies.
- **Module B – Facility Intelligence:** Top 10 / Bottom 10 (2024 scope), multi-fuel flags, facility-level Herfindahl-Hirschman Index (HHI).
- **Module C – Application Intelligence:** Prime mover consumption (`ST`, `GT`, `CT`, `CA`, `IC`, `OT`, `FC`) and fuel mixes.
- **Module D – Geographic Intelligence:** Country, Census region, state, verified city rankings, and verified EIA-860 coordinates.
- **Module E – Primary Title Intelligence:** Official 2022 NAICS industry classifications (+ documented legacy crosswalk for `322122` and `325188`).
- **Module F – Comparative Intelligence:** Cross-dimensional heatmaps (Fuel vs. Application, Facility vs. Fuel, State vs. Fuel, Primary Title vs. Fuel/Application).
- **Module G – Statistical Intelligence:** Mean/median/IQR/skewness/kurtosis, Tukey IQR & log-MAD outliers, Pareto 80/20 & Gini, Kruskal-Wallis & Mann-Whitney U tests, Spearman/Pearson correlation with causal caveats.
- **Module H – Temporal Intelligence:** 2022–2024 yearly, 36-month, quarterly, and seasonal trajectories.

---

## 11. SQL Database Architecture

Star schema defined in [`sql/schema.sql`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/sql/schema.sql) with 5 dimension tables (`dim_facility`, `dim_fuel`, `dim_application`, `dim_geography`, `dim_primary_title`), 1 monthly fact table (`fact_energy_consumption`, 32,448 rows), and `data_ingestion_logs`, plus 6 analytical views in [`sql/views.sql`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/sql/views.sql) and 10 reference queries in [`sql/analytical_queries.sql`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/sql/analytical_queries.sql).

SQL/Python parity was executed and verified in DuckDB (`total_mmbtu_rel_diff = 0.0`, `total_gwh_t_rel_diff = 1.51e-15`).

---

## 12. Power BI & Visualization Assets

> **Transparency Note:** No compiled `.pbix` file is included because Power BI Desktop is not automated in this environment. Instead, all import-ready data, theme styling, DAX formulas, data model relationships, and 4-page build specifications are provided.

- **Power BI Assets:** [`dashboard/theme.json`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/dashboard/theme.json), [`dashboard/dax_measures.md`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/dashboard/dax_measures.md), [`dashboard/data_model.md`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/dashboard/data_model.md), [`dashboard/powerbi_build_guide.md`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/dashboard/powerbi_build_guide.md), and 7 CSVs in `dashboard/powerbi_data/`.
- **Visualizations:** 13 static 300-DPI PNG charts in `outputs/charts/` and 3 interactive Plotly HTML visualizations in `outputs/interactive/` (including the U.S. choropleth + facility scatter map).

---

## 13. Key Findings & Evidence-Based Recommendations

- **Dominant Fuels:** Natural Gas (`NG`, `50.81%`, `4.27B MMBtu`) and Biomass (`BLQ` + `WDS` + bio-residues, `32.50%`, `2.73B MMBtu`) supply **83.31%** of industrial combustion thermal input.
- **Primary Application:** Steam Turbine / Boiler Systems (`ST`) account for **63.37%** (`5.32B MMBtu`), and **69.29%** of all fuel supports direct process steam/thermal use rather than electricity generation.
- **Geographic & Industrial Concentration:** Texas (`19.96%`) and Louisiana (`15.19%`) account for **35.14%** of national industrial thermal energy; Paperboard Mills (`32213`, `16.10%`) and Chemical Manufacturing (`325`, `15.85%`) lead NAICS Primary Titles.
- **Pareto Inequality:** **136 of 481 facilities (28.27%)** drive **80%** of total energy (Gini = `0.664`).

See [`reports/business_insights.md`](file:///c:/Users/Admin/OneDrive/Desktop/CombustionIQ/reports/business_insights.md) for evidence-based operational investigation opportunities (with explicit efficiency & fuel-switching caveats).

---

## 14. Installation, Execution & Testing Instructions

### Installation

```bash
python -m venv .venv
.venv\Scripts\activate        # On Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # Configure DATABASE_URL if loading PostgreSQL
```

### Execution

```bash
# 1. Download official EIA-923 (2022-2024), EIA-860 (2024), and Census NAICS 2022 files
python scripts/download_data.py

# 2. Run full pipeline (ingestion, cleaning, Pandera validation, SQL parity, charts, Power BI exports, reports)
python scripts/run_pipeline.py

# 3. Optional: Load into a live PostgreSQL instance configured in .env
python scripts/load_database.py --target postgres
```

### Testing & Code Quality

```bash
pytest
ruff check src tests scripts
black --check src tests scripts
```

---

## 15. Limitations & Future Enhancements

- **Scope Coverage:** EIA-923 covers industrial facilities with grid-connected thermal generation/CHP; purely thermal plants without electric generators are excluded.
- **Application Granularity:** Equipment is reported at the Prime Mover level (`ST`, `GT`, `CT`, `CA`, `IC`, `OT`, `FC`) rather than downstream end-uses (e.g., kilns, dryers, space heating).
- **No Production Denominators:** Without facility physical output (tons/barrels), gross MMBtu cannot measure thermodynamic efficiency or Specific Energy Consumption (SEC).
- **Future Enhancements:** Integrate EPA GHGRP facility-level emissions, EIA-860 Schedule 6D boiler design firing attributes, fuel price indices, and automated `.pbix` templating once Power BI Desktop is connected.

---

## 16. Attribution

- **Data Sources:** U.S. Energy Information Administration (Form EIA-923 & Form EIA-860) and U.S. Census Bureau (2022 NAICS).
- **License:** MIT License (`LICENSE`).
