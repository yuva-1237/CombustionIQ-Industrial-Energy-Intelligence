# CombustionIQ – Power BI Data Model & Relationship Specification

> **Status Note:** This repository provides the complete import-ready star-schema tables (`dashboard/powerbi_data/`), theme (`theme.json`), DAX measures (`dax_measures.md`), and step-by-step layout blueprint (`powerbi_build_guide.md`). A compiled `.pbix` binary is **not** fabricated or claimed because Power BI Desktop is not automated in this environment.

## 1. Tables in `dashboard/powerbi_data/`

| Table Name | Role | Grain | Row Count (2022–2024) |
|---|---|---|---|
| `fact_energy_consumption.csv` | Fact | 1 row per `(year, month, facility, application, fuel)` | 32,448 |
| `dim_facility.csv` | Dimension | 1 row per unique physical industrial `facility_id` | 481 |
| `dim_fuel.csv` | Dimension | 1 row per unique combustion `fuel_code` | 24 |
| `dim_application.csv` | Dimension | 1 row per unique prime mover `application_code` | 7 |
| `dim_geography.csv` | Dimension | 1 row per `(country, state_code, city_display)` | 409 |
| `dim_primary_title.csv` | Dimension | 1 row per unique `naics_code` (Census 2022 Primary Title) | 35 |
| `dim_date.csv` | Dimension | 1 row per reporting month (`2022-01-01` to `2024-12-01`) | 36 |

## 2. Star-Schema Relationships

Configure all relationships as **Many-to-One (`*:1`)** with **Single** cross-filter direction (Dimension filters Fact):

1. `fact_energy_consumption[facility_id]` $\rightarrow$ `dim_facility[facility_id]` (`*:1`, Single)
2. `fact_energy_consumption[fuel_id]` $\rightarrow$ `dim_fuel[fuel_id]` (`*:1`, Single)
3. `fact_energy_consumption[application_id]` $\rightarrow$ `dim_application[application_id]` (`*:1`, Single)
4. `fact_energy_consumption[geography_id]` $\rightarrow$ `dim_geography[geography_id]` (`*:1`, Single)
5. `fact_energy_consumption[primary_title_id]` $\rightarrow$ `dim_primary_title[primary_title_id]` (`*:1`, Single)
6. `fact_energy_consumption[reporting_date]` $\rightarrow$ `dim_date[date]` (`*:1`, Single)

## 3. Geographic Data Category Formatting

In **Model / Table View** inside Power BI Desktop, assign the following **Data Categories** to `dim_geography` columns before placing map visuals:
- `country` $\rightarrow$ **Country/Region**
- `state_name` $\rightarrow$ **State or Province**
- `city` $\rightarrow$ **City**
- `zip_code` $\rightarrow$ **Postal Code**
- `latitude` $\rightarrow$ **Latitude** (Summarization: *Don't summarize*)
- `longitude` $\rightarrow$ **Longitude** (Summarization: *Don't summarize*)
