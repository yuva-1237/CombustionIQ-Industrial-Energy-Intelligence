"""Module G: Statistical Intelligence — descriptive stats, robust outliers, Pareto, and comparisons."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from src.energy.conversion import mmbtu_to_gwh_thermal


def compute_descriptive_statistics(
    series: pd.Series, label: str = "energy_mmbtu"
) -> dict[str, Any]:
    """Compute parametric and non-parametric descriptive statistics on positive thermal energy."""
    clean = pd.to_numeric(series, errors="coerce").dropna()
    n = int(len(clean))
    if n == 0:
        return {"metric": label, "count": 0}

    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1

    # Mode on log10-binned energy (useful for continuous right-skewed industrial thermal data)
    log_vals = np.log10(clean[clean > 0])
    counts, edges = np.histogram(log_vals, bins="fd" if len(log_vals) > 10 else 5)
    modal_idx = int(np.argmax(counts))
    modal_range_mmbtu = (float(10 ** edges[modal_idx]), float(10 ** edges[modal_idx + 1]))

    mean_val = float(clean.mean())
    median_val = float(clean.median())
    std_val = float(clean.std(ddof=1)) if n > 1 else 0.0
    var_val = float(clean.var(ddof=1)) if n > 1 else 0.0

    return {
        "metric": label,
        "count": n,
        "sum_mmbtu": float(clean.sum()),
        "sum_gwh_t": mmbtu_to_gwh_thermal(float(clean.sum())),
        "mean_mmbtu": mean_val,
        "mean_gwh_t": mmbtu_to_gwh_thermal(mean_val),
        "median_mmbtu": median_val,
        "median_gwh_t": mmbtu_to_gwh_thermal(median_val),
        "modal_bin_low_mmbtu": modal_range_mmbtu[0],
        "modal_bin_high_mmbtu": modal_range_mmbtu[1],
        "std_mmbtu": std_val,
        "variance_mmbtu2": var_val,
        "cv_pct": (std_val / mean_val * 100.0) if mean_val > 0 else 0.0,
        "min_mmbtu": float(clean.min()),
        "q1_mmbtu": q1,
        "q3_mmbtu": q3,
        "iqr_mmbtu": iqr,
        "p90_mmbtu": float(clean.quantile(0.90)),
        "p99_mmbtu": float(clean.quantile(0.99)),
        "max_mmbtu": float(clean.max()),
        "skewness": float(stats.skew(clean)) if n > 2 else 0.0,
        "excess_kurtosis": float(stats.kurtosis(clean)) if n > 3 else 0.0,
    }


def detect_outliers_iqr_and_mad(
    df: pd.DataFrame,
    value_col: str = "energy_mmbtu",
    id_cols: list[str] | None = None,
) -> dict[str, Any]:
    """Identify high-magnitude industrial outliers via Tukey IQR and robust Modified Z-score (MAD).

    Note: In industrial combustion, extreme high values typically reflect genuine large-scale
    refineries, chemical complexes, and integrated pulp/paper mills—they are flagged for
    analytical visibility and NEVER silently removed.
    """
    if id_cols is None:
        id_cols = ["facility_id", "facility_name", "state_code", "primary_title"]

    vals = pd.to_numeric(df[value_col], errors="coerce").dropna()
    q1 = float(vals.quantile(0.25))
    q3 = float(vals.quantile(0.75))
    iqr = q3 - q1
    upper_iqr_fence = q3 + 1.5 * iqr
    lower_iqr_fence = max(0.0, q1 - 1.5 * iqr)

    # Robust Modified Z-Score on log10(energy) because industrial scale spans 5+ orders of magnitude
    log_vals = np.log10(df[value_col].clip(lower=1e-6))
    med_log = float(log_vals.median())
    mad_log = float(np.median(np.abs(log_vals - med_log)))
    mod_z = (
        0.6745 * (log_vals - med_log) / mad_log if mad_log > 0 else pd.Series(0.0, index=df.index)
    )

    out_df = df.copy()
    out_df["is_iqr_upper_outlier"] = out_df[value_col] > upper_iqr_fence
    out_df["log10_modified_z"] = mod_z
    out_df["is_mad_log_outlier"] = mod_z.abs() > 3.5

    iqr_outliers = out_df[out_df["is_iqr_upper_outlier"]].sort_values(value_col, ascending=False)
    mad_outliers = out_df[out_df["is_mad_log_outlier"]].sort_values(value_col, ascending=False)

    keep_cols = [c for c in id_cols if c in out_df.columns] + [
        value_col,
        "energy_gwh_t",
        "log10_modified_z",
        "is_iqr_upper_outlier",
        "is_mad_log_outlier",
    ]
    keep_cols = [c for c in keep_cols if c in out_df.columns]

    return {
        "summary": {
            "total_evaluated": int(len(vals)),
            "q1_mmbtu": q1,
            "q3_mmbtu": q3,
            "iqr_mmbtu": iqr,
            "lower_iqr_fence_mmbtu": lower_iqr_fence,
            "upper_iqr_fence_mmbtu": upper_iqr_fence,
            "iqr_outlier_count": int(len(iqr_outliers)),
            "iqr_outlier_share_pct": float(len(iqr_outliers) / len(vals) * 100.0),
            "iqr_outlier_energy_share_pct": float(
                iqr_outliers[value_col].sum() / vals.sum() * 100.0
            ),
            "mad_log_outlier_count": int(len(mad_outliers)),
        },
        "iqr_outliers_table": iqr_outliers[keep_cols].head(25).reset_index(drop=True),
    }


def _gini_coefficient(values: np.ndarray) -> float:
    """Compute Gini coefficient (0 = perfect equality, 1 = maximal concentration)."""
    arr = np.sort(np.asarray(values, dtype=np.float64))
    arr = arr[arr >= 0]
    n = arr.size
    if n == 0 or arr.sum() == 0:
        return 0.0
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * arr)) / (n * np.sum(arr)) - (n + 1.0) / n)


def compute_concentration_and_pareto(facility_df: pd.DataFrame) -> dict[str, Any]:
    """Compute Pareto 80/20 breakdown, Gini coefficient, and HHI across facilities."""
    ordered = facility_df.sort_values("total_mmbtu", ascending=False).reset_index(drop=True)
    total = float(ordered["total_mmbtu"].sum())
    n = len(ordered)

    ordered["rank"] = np.arange(1, n + 1)
    ordered["facility_pct"] = ordered["rank"] / n * 100.0
    ordered["share_pct"] = ordered["total_mmbtu"] / total * 100.0 if total > 0 else 0.0
    ordered["cumulative_energy_pct"] = ordered["share_pct"].cumsum()

    facs_for_80 = int((ordered["cumulative_energy_pct"] <= 80.0).sum() + 1)
    facs_for_80 = min(facs_for_80, n)
    top_20_pct_count = max(1, int(np.ceil(0.20 * n)))
    top_20_pct_energy_share = float(ordered.head(top_20_pct_count)["share_pct"].sum())
    gini = _gini_coefficient(ordered["total_mmbtu"].to_numpy())
    hhi = float(((ordered["share_pct"] / 100.0) ** 2).sum())

    return {
        "summary": {
            "total_facilities": n,
            "facilities_accounting_for_80pct_energy": facs_for_80,
            "pct_of_facilities_for_80pct_energy": round(facs_for_80 / n * 100.0, 2) if n else 0.0,
            "top_20pct_facilities_count": top_20_pct_count,
            "top_20pct_facilities_energy_share_pct": round(top_20_pct_energy_share, 2),
            "gini_coefficient": round(gini, 4),
            "facility_hhi": round(hhi, 5),
        },
        "pareto_table": ordered,
    }


def run_group_comparisons(annual_df: pd.DataFrame) -> dict[str, Any]:
    """Perform non-parametric group tests & correlation checks with explicit causal caveats."""
    results: dict[str, Any] = {}

    # 1. Kruskal-Wallis test across Fuel Categories (non-normal, right-skewed groups)
    fuel_groups = [
        g["energy_mmbtu"].to_numpy() for _, g in annual_df.groupby("fuel_category") if len(g) >= 5
    ]
    if len(fuel_groups) >= 2:
        h_stat, p_val = stats.kruskal(*fuel_groups)
        n_obs = sum(len(g) for g in fuel_groups)
        k = len(fuel_groups)
        eps_sq = max(0.0, (h_stat - k + 1) / (n_obs - k)) if n_obs > k else 0.0
        results["kruskal_fuel_category"] = {
            "test": "Kruskal-Wallis H test (energy_mmbtu across fuel_category)",
            "groups_tested": k,
            "h_statistic": float(h_stat),
            "p_value": float(p_val),
            "epsilon_squared_effect_size": float(eps_sq),
            "statistically_significant_alpha_0_05": bool(p_val < 0.05),
        }

    # 2. Mann-Whitney U test comparing Cogen vs Non-Cogen Industrial facility annual energy
    canon_sector = annual_df.sort_values(
        ["reporting_year", "energy_mmbtu"], ascending=[False, False]
    ).drop_duplicates(subset=["facility_id"], keep="first")[["facility_id", "sector_name"]]
    fac_sector = (
        annual_df.groupby("facility_id")["energy_mmbtu"]
        .sum()
        .reset_index()
        .merge(canon_sector, on="facility_id", how="left")
    )
    cogen = fac_sector[fac_sector["sector_name"] == "Industrial NAICS Cogen"][
        "energy_mmbtu"
    ].to_numpy()
    non_cogen = fac_sector[fac_sector["sector_name"] == "Industrial NAICS Non-Cogen"][
        "energy_mmbtu"
    ].to_numpy()
    if len(cogen) >= 5 and len(non_cogen) >= 5:
        u_stat, p_val = stats.mannwhitneyu(cogen, non_cogen, alternative="two-sided")
        rank_biserial = 1.0 - (2.0 * u_stat) / (len(cogen) * len(non_cogen))
        results["mannwhitney_cogen_vs_noncogen"] = {
            "test": "Mann-Whitney U (Industrial Cogen vs Non-Cogen facility energy)",
            "n_cogen": int(len(cogen)),
            "n_non_cogen": int(len(non_cogen)),
            "median_cogen_mmbtu": float(np.median(cogen)),
            "median_non_cogen_mmbtu": float(np.median(non_cogen)),
            "u_statistic": float(u_stat),
            "p_value": float(p_val),
            "rank_biserial_correlation": float(rank_biserial),
            "statistically_significant_alpha_0_05": bool(p_val < 0.05),
        }

    # 3. Spearman rank correlation between Fuel Input (MMBtu) and Net Electricity Generation (MWh)
    valid_corr = annual_df[(annual_df["energy_mmbtu"] > 0) & (annual_df["net_generation_mwh"] > 0)]
    if len(valid_corr) >= 10:
        rho, p_rho = stats.spearmanr(valid_corr["energy_mmbtu"], valid_corr["net_generation_mwh"])
        r_pear, p_pear = stats.pearsonr(
            np.log10(valid_corr["energy_mmbtu"]), np.log10(valid_corr["net_generation_mwh"])
        )
        results["correlation_fuel_vs_netgen"] = {
            "pair": "Total Fuel Input (MMBtu) vs Net Generation (MWh) [for electricity-generating rows]",
            "n": int(len(valid_corr)),
            "spearman_rho": float(rho),
            "spearman_p_value": float(p_rho),
            "log10_pearson_r": float(r_pear),
            "log10_pearson_p_value": float(p_pear),
            "caveat": (
                "Correlation does not imply causation or thermodynamic efficiency; "
                "cogeneration facilities allocate substantial fuel to industrial process steam "
                "not captured in net MWh alone."
            ),
        }

    return results


def run_statistical_suite(annual_df: pd.DataFrame) -> dict[str, Any]:
    """Run full Module G statistical suite on record-level and facility-level thermal energy."""
    canon_fac = annual_df.sort_values(
        ["reporting_year", "energy_mmbtu"], ascending=[False, False]
    ).drop_duplicates(subset=["facility_id"], keep="first")[
        ["facility_id", "facility_name", "state_code", "primary_title", "sector_name"]
    ]
    fac_totals = (
        annual_df.groupby("facility_id", dropna=False)
        .agg(total_mmbtu=("energy_mmbtu", "sum"), total_gwh_t=("energy_gwh_t", "sum"))
        .reset_index()
        .merge(canon_fac, on="facility_id", how="left")
    )
    fac_totals["energy_mmbtu"] = fac_totals["total_mmbtu"]
    fac_totals["energy_gwh_t"] = fac_totals["total_gwh_t"]

    return {
        "record_level_descriptive": compute_descriptive_statistics(
            annual_df["energy_mmbtu"], label="annual_record_mmbtu"
        ),
        "facility_level_descriptive": compute_descriptive_statistics(
            fac_totals["total_mmbtu"], label="facility_total_mmbtu_2022_2024"
        ),
        "facility_outliers": detect_outliers_iqr_and_mad(fac_totals, value_col="total_mmbtu"),
        "facility_pareto_concentration": compute_concentration_and_pareto(fac_totals),
        "group_comparisons": run_group_comparisons(annual_df),
    }
