# CombustionIQ – Statistical Analysis Findings (Module G)

## 1. Descriptive Statistics (2022–2024)

| Metric | Annual Facility-Fuel-App Record Level ($n = 2,704$) | Facility Cumulative Level ($n = 481$) |
|---|---|---|
| Sum (MMBtu) | 8,398,351,778 | 8,398,351,778 |
| Sum ($\text{GWh}_t$) | 2,461,313.35 | 2,461,313.35 |
| Mean (MMBtu) | 3,105,899.3 | 17,460,190.8 |
| Median (MMBtu) | 1,255,819.5 | 5,698,267.0 |
| Modal Log-Bin Range (MMBtu) | 1,936,080 – 2,927,856 | 2,544,483 – 5,171,653 |
| Std. Deviation (MMBtu) | 5,101,729.6 | 25,291,425.5 |
| Coefficient of Variation (%) | 164.3% | 144.9% |
| Minimum / Maximum (MMBtu) | 1 / 52,958,342 | 30 / 179,381,986 |
| Q1 / Q3 / IQR (MMBtu) | 203,500 / 3,756,255 / 3,552,755 | 1,515,995 / 24,451,106 / 22,935,111 |
| Skewness / Excess Kurtosis | 3.76 / 20.65 | 2.37 / 7.13 |

**Interpretation:** Both record-level (skewness = 3.76) and facility-level (skewness = 2.37) distributions exhibit strong positive right skew, where mean facility energy (17.46M MMBtu) is **3.06x** the median (5.70M MMBtu). Non-parametric medians and IQRs are therefore essential alongside arithmetic means.

## 2. Concentration & Pareto Analysis

- **80% Cumulative Energy Threshold:** **136** of 481 facilities (**28.27%**) account for 80% of total industrial combustion energy.
- **Top 20% Facility Share:** The top 97 facilities consume **68.45%** of total thermal energy.
- **Gini Coefficient:** **0.6640** (substantial structural concentration in energy-intensive refining, chemical, and pulp/paper complexes).
- **Facility HHI:** **0.00643** (diversified across 481 sites nationally, though heavily concentrated within specific sectors/regions).

## 3. Robust Outlier Detection (Tukey IQR & Log-MAD)

- **Tukey Upper IQR Fence ($Q_3 + 1.5 \times \text{IQR}$):** `58,853,772` MMBtu.
- **Upper IQR Outliers:** **33 facilities** (6.86% of plants) exceed the upper IQR fence, yet account for **34.26%** of total industrial thermal energy.
- **Log10 Modified Z-Score ($|M_i| > 3.5$):** **18** extreme tail records (predominantly ultra-small standby/backup units on the lower log tail).
- **Analytical Retention Rule:** All high-magnitude outliers represent verified mega-scale refineries, chemical cogeneration complexes, and integrated paper mills; none are removed.

## 4. Non-Parametric Group Comparisons & Correlation

1. **Fuel Category Differences (Kruskal-Wallis H):** $H = 688.93$, $p = 1.21e-146$, effect size $\varepsilon^2 = 0.2535$. Energy consumption distributions differ significantly across the 6 fuel categories.
2. **Industrial Cogen vs. Non-Cogen (Mann-Whitney U):** Cogen facilities ($n = 407$, median = `8,066,434` MMBtu) consume roughly **22.7x** the median thermal energy of Non-Cogen facilities ($n = 74$, median = `354,920` MMBtu; $U = 26,006$, $p = 2.46e-23$, rank-biserial $r = -0.727$).
3. **Fuel Input vs. Net Generation Correlation:** Spearman $\rho = 0.8733$ ($p < 10^{-100}$), $\log_{10}$ Pearson $r = 0.9095$. *Caveat:* Correlation does not imply causation or energy efficiency; cogeneration facilities direct 69.3% of total fuel input toward industrial process steam rather than electricity generation.
