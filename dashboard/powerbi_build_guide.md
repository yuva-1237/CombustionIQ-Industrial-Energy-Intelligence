# CombustionIQ – 4-Page Power BI Dashboard Build Guide

## Prerequisites & Data Import

1. Open **Power BI Desktop** (latest version).
2. **Import Theme:** `View` $\rightarrow$ `Themes` $\rightarrow$ `Browse for themes` $\rightarrow$ select [`dashboard/theme.json`](theme.json).
3. **Import Data:** `Get Data` $\rightarrow$ `Text/CSV` and load all 7 files from `dashboard/powerbi_data/`:
   - `fact_energy_consumption.csv`
   - `dim_facility.csv`
   - `dim_fuel.csv`
   - `dim_application.csv`
   - `dim_geography.csv`
   - `dim_primary_title.csv`
   - `dim_date.csv`
4. **Configure Model:** Apply relationships and geo data categories per [`dashboard/data_model.md`](data_model.md). Mark `dim_date` as a Date Table using `dim_date[date]`.
5. **Create Measures:** Add all DAX measures from [`dashboard/dax_measures.md`](dax_measures.md).

---

## Global Slicers Panel (Consistent Across All 4 Pages)

Place a sleek left or top slicer bar (`#1C2541` background) synced across all 4 pages:
- `dim_date[reporting_year]` (Dropdown / Tile)
- `dim_fuel[fuel_category]` & `dim_fuel[fuel_name]`
- `dim_application[application_name]`
- `dim_geography[state_name]` & `dim_geography[city_display]`
- `dim_primary_title[primary_title]`
- `dim_facility[facility_name]` (Search enabled)

---

## Page 1: Executive Overview

- **Top KPI Cards (7 cards across top row):**
  1. `[Total MMBtu]` (formatted `0.00,,"B MMBtu"`)
  2. `[Total GWh_t]` (formatted `0.00,,"M GWhₜ"`)
  3. `[Total Facilities]`
  4. `[Total Fuel Categories]` (Distinct fuels)
  5. `[Total Applications]`
  6. `[Highest Energy-Consuming Fuel]`
  7. `[Highest Energy-Consuming Facility]`
- **Left Visual:** Donut Chart — `dim_fuel[fuel_category]` by `[Total MMBtu]` (`% of grand total`).
- **Right Visual:** Horizontal Bar Chart — Top 10 `dim_facility[facility_name]` filtered by `[Facility Consumption Rank] <= 10`, values `[Total MMBtu]` with tooltip `[Total GWh_t]`.
- **Bottom Visual:** Area / Line Chart — `dim_date[date]` by `[Total MMBtu]` showing monthly trajectory (Jan 2022 – Dec 2024).

## Page 2: Fuel Intelligence

- **Top KPI Strip:** `[Total MMBtu]`, `[Total GWh_t]`, `[Highest Energy-Consuming Fuel]`, `[Fuel Consumption Share %]`.
- **Left Bar Chart:** `dim_fuel[fuel_name]` by `[Total MMBtu]` & `[Total GWh_t]` (Clustered Bar / Dual Tooltip).
- **Top-Right Stacked Bar:** `dim_application[application_name]` vs `[Total MMBtu]` legend `dim_fuel[fuel_category]`.
- **Middle-Right Treemap/Bar:** `dim_fuel[fuel_category]` showing `[Fuel Consumption Share %]`.
- **Bottom Detail Matrix:** Rows `dim_facility[facility_name]`, Columns `dim_fuel[fuel_category]`, Values `[Total MMBtu]` & `[Fuel Consumption Share %]` (fuel dependency per facility).

## Page 3: Geographic Intelligence

- **Left Interactive Map (Azure Map / Filled Map + Bubble Layer):**
  - Choropleth layer: `dim_geography[state_name]` colored by `[Total MMBtu]`
  - Point layer (filtered to `dim_geography[has_verified_coordinates] = TRUE()`): `latitude`, `longitude`, bubble size `[Total MMBtu]`, tooltip `facility_name`, `city`, `[Total GWh_t]`.
- **Top-Right Bar Chart:** Top 15 `dim_geography[state_name]` by `[Total MMBtu]`.
- **Middle-Right Bar Chart:** Top 15 `dim_geography[city]` (exclude `"City Unavailable"`) by `[Total MMBtu]`.
- **Bottom Stacked Bar:** `dim_geography[census_region_name]` by `[Total MMBtu]`, legend `dim_fuel[fuel_category]`.

## Page 4: Facility & Application Intelligence

- **Top-Left Bar Chart:** `dim_application[application_name]` ranked by `[Total MMBtu]` (`[Application Consumption Share %]`).
- **Top-Right Bar Chart:** Top 15 `dim_primary_title[primary_title]` by `[Total MMBtu]` (`[Primary Title Consumption Share %]`).
- **Middle Matrix (Heatmap Conditional Formatting):** Rows `dim_facility[facility_name]` (Top 20), Columns `dim_fuel[fuel_category]`, Values `[Total MMBtu]`.
- **Bottom-Left Matrix (Heatmap):** Rows `dim_application[application_name]`, Columns `dim_fuel[fuel_category]`, Values `[Total MMBtu]`.
- **Bottom-Right Clustered Bar:** `dim_primary_title[industry_sector_group]` by `[Total MMBtu]`, legend `dim_application[application_group]`.

---

## Validation Checklist (Expected Unfiltered 2022–2024 Values)

Verify these exact numbers in Power BI Desktop immediately after loading data:
- **Total MMBtu:** `8,398,351,778`
- **Total GWhₜ:** `2,461,313.35`
- **Total Facilities:** `481`
- **Total Fuel Types / Applications / Primary Titles:** `24` / `7` / `35`
- **Highest-Consuming Fuel:** `Natural Gas` (`4,266,870,346 MMBtu`, `50.81%`)
- **Highest-Consuming Facility (2022–2024 cumulative):** `Plaquemine Cogeneration Plant` (`179,381,986 MMBtu`)
- **Highest-Consuming State:** `Texas` (`1,675,896,249 MMBtu`, `19.96%`)
