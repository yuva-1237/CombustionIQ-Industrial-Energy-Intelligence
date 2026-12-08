# CombustionIQ – Data Quality Report

**Scope:** U.S. Energy Information Administration (EIA) Form EIA-923 & Form EIA-860, Industrial Sectors (EIA Sectors 6 & 7: `Industrial NAICS Non-Cogen` and `Industrial NAICS Cogen`), Reporting Years **2022–2024**.

## 1. Ingestion & Filtering Audit

| Audit Stage | Record Count | Notes |
|---|---|---|
| Raw EIA-923 Page 1 Rows (2022–2024) | 51,504 | All sectors (Utilities, IPPs, Commercial, Industrial) |
| Industrial Sector Scope Rows | 4,432 | Filtered to `Industrial NAICS Cogen` & `Industrial NAICS Non-Cogen` |
| Excluded: Non-Combustion Renewables (`SUN`, `WND`, `WAT`) | 315 | 13,806,454 MMBtu imputed fossil-equivalency excluded from combustion totals |
| Excluded: EIA Statistical Bucket (`Plant Id = 99999`) | 61 | 67,603,555 MMBtu `State-Fuel Level Increment` aggregate bucket excluded from facility analytics |
| Zero-Energy Inactive Fuel Lines | 1,352 | Active fuel lines with 0 MMBtu annual consumption |
| Invalid Negative Energy Rows | 0 | Verified 0 negative energy records |
| Missing Annual Energy Rows | 0 | Never imputed to zero |
| Duplicate Business Keys Removed | 0 | Checked on `(reporting_year, facility_id, application_code, fuel_code)` |
| **Final Validated Annual Combustion Rows** | **2,704** | Pandera `AnnualCombustionSchema` passed |
| **Final Validated Monthly Combustion Rows** | **32,448** | Pandera `MonthlyCombustionSchema` passed |

## 2. Entity & Coverage Summary

- **Distinct Physical Industrial Facilities:** 481
- **Distinct Combustion Fuel Codes / Categories:** 24 fuels across 6 categories
- **Distinct Industrial Applications (Prime Movers):** 7
- **Distinct Primary Title Classifications (NAICS):** 35
- **Geographic Coverage:** United States — 48 states, 378 verified cities (98.48% verified Lat/Lon match in Form EIA-860)
- **Reporting Period Coverage:** Years [2022, 2023, 2024] (36 monthly periods, Jan 2022 – Dec 2024)
- **Annual vs. Monthly Reconciliation:** Annual sum = 8,398,351,778 MMBtu; Monthly sum = 8,398,351,778 MMBtu (discrepancy = 0.000000%)

## 3. Columns with Non-Zero Missingness

| column_name | missing_pct |
| --- | --- |
| county | 1.52 |
| city | 1.52 |
| zip_code | 1.52 |
| latitude | 1.52 |
| longitude | 1.52 |

*Note: Geographic fields (`city`, `county`, `zip_code`, `latitude`, `longitude`) are missing on 1.52% of records (retired or industrial plants absent from the 2024 EIA-860 Plant frame). Missing coordinates are preserved as null (`City Unavailable`) and never fabricated.*
