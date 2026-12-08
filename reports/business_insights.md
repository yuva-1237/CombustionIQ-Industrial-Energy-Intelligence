# CombustionIQ – Business Intelligence & Operational Recommendations

## 1. Evidence-Based Key Insights (2022–2024)

1. **Natural Gas & Biomass Dominate Industrial Thermal Input:**
   - **Natural Gas (`NG`)** is the #1 fuel, consuming **4.267B MMBtu** (**1,250.5k $\text{GWh}_t$**, **50.81%** of total energy).
   - **Black Liquor (`BLQ`)** is #2 at **1.875B MMBtu** (**22.33%**), driven by chemical recovery boilers in pulp/paper mills. Combined with Wood/Wood Waste Solids, **Biomass supplies 32.50%** of all reported industrial thermal energy.
2. **Process Steam & CHP Drive Industrial Heat Demand:**
   - **Steam Turbine / Boiler System (ST)** accounts for **63.37%** (5.322B MMBtu) of combustion thermal input.
   - Across all industrial facilities, **69.29%** (`5.819B MMBtu`) of fuel input supports direct thermal/process steam demand rather than electricity generation.
3. **Extreme Geographic & Industrial Concentration:**
   - **Texas (TX)** leads at **19.96%** (`1.676B MMBtu`), followed by **Louisiana (LA)** at **15.19%** (`1.275B MMBtu`) — together representing **35.14% of U.S. industrial thermal combustion** in the dataset, concentrated along Gulf Coast petrochemical and refining corridors.
   - By NAICS Primary Title, **Paperboard Mills (`32213`)** ranks #1 at **16.10%**, followed closely by Basic Chemical Manufacturing, Paper Manufacturing, and Petroleum Refineries.
4. **High Facility Pareto Concentration & Single-Fuel Dependency:**
   - Just **136 facilities (28.27%)** consume **80%** of total energy, while the top 33 IQR-outlier mega-facilities represent **34.26%** of all consumption.
   - In 2024, **261 of 451 active facilities (57.9%)** relied on a single combustion fuel (`HHI = 1.0`), led by `Plaquemine Cogeneration Plant` (`59.8M MMBtu` in 2024).

## 2. Actionable Opportunities for Further Investigation

> **Methodological Caveat:** Form EIA-923 does not report facility production output (e.g., tons of paperboard or barrels refined), fuel commodity prices, boiler thermal efficiencies, or equipment retrofit constraints. Therefore, high consumption does *not* imply operational inefficiency, and fuel-switching cannot be assumed to cut costs or emissions without site-level engineering audits.

1. **Targeted Energy Audits on Top-Quartile Steam Boiler & CHP Complexes:**
   - Prioritize sub-metering, flue-gas heat recovery, and steam trap audits across the **136 facilities driving 80% of demand** (particularly Gulf Coast chemical/refining CHP hubs in TX and LA), where marginal thermal recovery gains yield outsized MMBtu reductions.
2. **Fuel-Flexibility & Supply Resilience Assessment for Single-Fuel Plants:**
   - Evaluate dual-fuel burner feasibility and interruption risk for the **261 single-fuel facilities** in 2024, incorporating local natural gas basis pricing, backup distillate/fuel oil logistics, and process temperature constraints.
3. **Coal-to-Lower-Carbon or Waste-Heat Feasibility Studies (Coal Share = 6.24%):**
   - Coal (`SUB` and `BIT`, 524.3M MMBtu combined across 2022–2024) is concentrated almost exclusively in Steam Turbine / Boiler systems (`ST`). Investigate equipment compatibility, fuel price differentials, boiler derating impacts, and regional emission factors before evaluating fuel substitution.
4. **Expanded End-Use Sub-Metering Beyond Prime Mover Granularity:**
   - Integrate unit-level boiler firing data (EIA-860 Schedule 6D) and facility production denominators (tons/units produced) to compute true Specific Energy Consumption (SEC, $\text{MMBtu/ton}$) rather than relying solely on gross MMBtu totals.
