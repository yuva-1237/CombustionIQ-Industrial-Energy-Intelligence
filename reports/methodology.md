# CombustionIQ – Methodology & Architecture Documentation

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

- **MMBtu to Thermal Gigawatt-Hours ($\text{GWh}_t$):**
  $$\text{GWh}_t = \text{MMBtu} \times 0.000293071$$
- **Reverse Conversion:**
  $$\text{MMBtu} = \text{GWh}_t \times 3412.142$$
- **Integrity Rules:** Full `float64` precision is retained during aggregation; missing values remain `NaN`; negative inputs are rejected unless explicitly flagged; double conversion is blocked via `is_energy_converted`; and $\text{GWh}_t$ is strictly labeled as **thermal energy**, never electrical output.
- **Dataset Conversion Check:** Total MMBtu = `8,398,351,778` $\rightarrow$ Total $\text{GWh}_t$ = `2,461,313.35` (discrepancy = `1.89e-16`).

## 4. Pipeline & SQL Verification Architecture

`Raw EIA Workbooks` $\rightarrow$ `Ingestion & SHA-256 Logging` $\rightarrow$ `Cleaning & Enrichment` $\rightarrow$ `Pandera Schema Validation` $\rightarrow$ `Parquet/CSV Staging` $\rightarrow$ `Star-Schema SQL Warehouse` $\rightarrow$ `Analytics, Statistics & Visualization`.

- **SQL/Python Parity Check:** Executed against DuckDB (`sql/schema.sql`, `sql/views.sql`) with `all_passed = True` (max relative difference across totals, fuels, applications, states, and Primary Titles = `0.00e+00`).
