# CombustionIQ – Final Industrial Energy Intelligence Report

**Reporting Scope:** U.S. Industrial Combustion & Cogeneration Facilities (Form EIA-923 & Form EIA-860, 2022–2024)  
**Primary Unit:** MMBtu | **Converted Thermal Unit:** $\text{GWh}_t$ ($\text{MMBtu} \times 0.000293071$)

## Executive KPI Summary

| KPI | Value |
|---|---|
| Total Thermal Fuel Consumption (MMBtu) | **8,398,351,778 MMBtu** |
| Total Thermal Fuel Consumption ($\text{GWh}_t$) | **2,461,313.35 $\text{GWh}_t$** |
| Direct Process / Steam Thermal Input | **5,819,320,898 MMBtu (69.29%)** |
| Unique Physical Industrial Facilities | **481** |
| Average / Median Cumulative Facility Energy | **17,460,191** / **5,698,267 MMBtu** |
| Highest-Consuming Fuel | **Natural Gas (NG) (50.81%)** |
| Highest-Consuming Facility (2022–2024) | **Plaquemine Cogeneration Plant (ID 55419) (179,381,986 MMBtu)** |
| Highest-Consuming Application | **Steam Turbine / Boiler System (ST) (63.37%)** |
| Highest-Consuming State | **Texas (TX) (19.96%)** |
| Highest-Consuming Primary Title | **Paperboard Mills (16.10%)** |
| Top 10 Facilities Contribution | **14.60%** |

## 1. Fuel Intelligence (Module A)

| Fuel Category | Facilities | Total MMBtu | Total GWh_t | Share (%) |
| --- | --- | --- | --- | --- |
| Natural Gas | 385 | 4,266,870,346.00 | 1,250,495.96 | 50.81 |
| Biomass | 140 | 2,729,329,563.00 | 799,887.34 | 32.50 |
| Process & Other Gases | 63 | 688,101,476.00 | 201,662.59 | 8.19 |
| Coal | 47 | 524,342,473.00 | 153,669.57 | 6.24 |
| Petroleum & Fuel Oil | 110 | 103,862,764.00 | 30,439.16 | 1.24 |
| Other Thermal Fuels | 51 | 85,845,156.00 | 25,158.73 | 1.02 |

## 2. Industrial Application Intelligence (Module C)

| Industrial Application | Facilities | Total MMBtu | Total GWh_t | Share (%) |
| --- | --- | --- | --- | --- |
| Steam Turbine / Boiler System (ST) | 278 | 5,322,142,996.00 | 1,559,765.77 | 63.37 |
| Combustion Gas Turbine (GT) | 146 | 1,522,032,778.00 | 446,063.67 | 18.12 |
| Combined-Cycle Combustion Turbine (CT) | 30 | 1,296,511,248.00 | 379,969.85 | 15.44 |
| Combined-Cycle Steam / HRSG (CA) | 22 | 189,758,892.00 | 55,612.83 | 2.26 |
| Other Thermal Combustion Unit (OT) | 4 | 34,979,844.00 | 10,251.58 | 0.42 |
| Internal Combustion Engine (IC) | 63 | 29,576,924.00 | 8,668.14 | 0.35 |
| Fuel Cell System (FC) | 4 | 3,349,096.00 | 981.52 | 0.04 |

## 3. Geographic Intelligence – Top 10 States (Module D)

| State | State Name | Facilities | Total MMBtu | Total GWh_t | Share (%) |
| --- | --- | --- | --- | --- | --- |
| TX | Texas | 51 | 1,675,896,249.00 | 491,156.59 | 19.96 |
| LA | Louisiana | 37 | 1,275,310,943.00 | 373,756.65 | 15.19 |
| GA | Georgia | 16 | 577,905,546.00 | 169,367.36 | 6.88 |
| AL | Alabama | 15 | 507,587,052.00 | 148,759.04 | 6.04 |
| CA | California | 69 | 503,521,077.00 | 147,567.43 | 6.00 |
| FL | Florida | 19 | 302,143,752.00 | 88,549.57 | 3.60 |
| IN | Indiana | 22 | 289,861,948.00 | 84,950.13 | 3.45 |
| VA | Virginia | 11 | 235,459,285.00 | 69,006.29 | 2.80 |
| TN | Tennessee | 5 | 212,253,995.00 | 62,205.49 | 2.53 |
| PA | Pennsylvania | 16 | 204,272,708.00 | 59,866.41 | 2.43 |

## 4. Primary Title Intelligence – Top 10 NAICS Industries (Module E)

| NAICS | Primary Title | Facilities | Total MMBtu | Share (%) |
| --- | --- | --- | --- | --- |
| 32213 | Paperboard Mills | 39 | 1,352,529,863.00 | 16.10 |
| 325 | Chemical Manufacturing | 57 | 1,330,854,202.00 | 15.85 |
| 322 | Paper Manufacturing | 47 | 1,188,536,872.00 | 14.15 |
| 32411 | Petroleum Refineries | 36 | 1,102,359,071.00 | 13.13 |
| 322122 | Newsprint Mills (Legacy NAICS 322122) | 37 | 1,016,170,743.00 | 12.10 |
| 311 | Food Manufacturing | 62 | 553,916,043.00 | 6.60 |
| 325211 | Plastics Material and Resin Manufacturing | 10 | 298,104,992.00 | 3.55 |
| 3311 | Iron and Steel Mills and Ferroalloy Manufacturing | 11 | 289,448,360.00 | 3.45 |
| 32512 | Industrial Gas Manufacturing | 6 | 194,573,418.00 | 2.32 |
| 324 | Petroleum and Coal Products Manufacturing | 14 | 179,113,216.00 | 2.13 |

## 5. Temporal Trajectory (Module H)

| Year | Active Facilities | Total MMBtu | Total GWh_t |
| --- | --- | --- | --- |
| 2022 | 475 | 2,860,771,780.00 | 838,409.25 |
| 2023 | 465 | 2,795,784,391.00 | 819,363.33 |
| 2024 | 451 | 2,741,795,607.00 | 803,540.78 |

## 6. Cross-Verification Summary

- **Thermal Conversion Verification:** Discrepancy between summed `energy_gwh_t` and `total_mmbtu * 0.000293071` = `1.89e-16`.
- **SQL vs. Python Parity:** Verified in DuckDB across totals, fuels, applications, states, and Primary Titles (`all_passed = True`).
- **Power BI Readiness:** 7 star-schema CSV tables, `theme.json`, `dax_measures.md`, `data_model.md`, and `powerbi_build_guide.md` are prepared in `dashboard/`. (No `.pbix` binary is included as Power BI Desktop is not automated in this environment.)
