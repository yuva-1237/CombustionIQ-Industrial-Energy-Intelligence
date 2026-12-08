"""Analytical modules A-F, H and KPI computations for CombustionIQ."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.energy.conversion import mmbtu_to_gwh_thermal


def _aggregate_with_share(
    df: pd.DataFrame,
    group_cols: list[str],
    *,
    total_mmbtu: float | None = None,
) -> pd.DataFrame:
    """Aggregate MMBtu, GWh_t, thermal process MMBtu, facility count, and share %."""
    denom = float(df["energy_mmbtu"].sum()) if total_mmbtu is None else float(total_mmbtu)
    agg = (
        df.groupby(group_cols, dropna=False)
        .agg(
            record_count=("source_record_id", "count"),
            facility_count=("facility_id", "nunique"),
            total_mmbtu=("energy_mmbtu", "sum"),
            total_gwh_t=("energy_gwh_t", "sum"),
            elec_fuel_mmbtu=("elec_fuel_mmbtu", "sum"),
            thermal_process_mmbtu=("thermal_process_mmbtu", "sum"),
            mean_record_mmbtu=("energy_mmbtu", "mean"),
            median_record_mmbtu=("energy_mmbtu", "median"),
        )
        .reset_index()
        .sort_values("total_mmbtu", ascending=False)
        .reset_index(drop=True)
    )
    agg["share_pct"] = np.where(denom > 0, agg["total_mmbtu"] / denom * 100.0, 0.0)
    agg["cumulative_share_pct"] = agg["share_pct"].cumsum()
    agg["rank"] = np.arange(1, len(agg) + 1)
    return agg


def run_fuel_intelligence(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Module A: Fuel consumption totals, shares, category mix, application & regional dependency."""
    total_mmbtu = float(df["energy_mmbtu"].sum())
    by_fuel = _aggregate_with_share(
        df, ["fuel_code", "fuel_name", "fuel_category"], total_mmbtu=total_mmbtu
    )
    by_category = _aggregate_with_share(df, ["fuel_category"], total_mmbtu=total_mmbtu)

    fuel_by_app = (
        df.groupby(["fuel_name", "application_name"], dropna=False)["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
    )
    fuel_by_app["energy_gwh_t"] = mmbtu_to_gwh_thermal(fuel_by_app["energy_mmbtu"])

    fuel_by_region = (
        df.groupby(["census_region_name", "fuel_category"], dropna=False)["energy_mmbtu"]
        .sum()
        .reset_index()
    )
    reg_totals = fuel_by_region.groupby("census_region_name")["energy_mmbtu"].transform("sum")
    fuel_by_region["regional_fuel_share_pct"] = np.where(
        reg_totals > 0, fuel_by_region["energy_mmbtu"] / reg_totals * 100.0, 0.0
    )
    fuel_by_region["energy_gwh_t"] = mmbtu_to_gwh_thermal(fuel_by_region["energy_mmbtu"])

    most_frequent = by_fuel.sort_values("record_count", ascending=False).head(1)
    highest_consuming = by_fuel.head(1)

    return {
        "by_fuel": by_fuel,
        "by_fuel_category": by_category,
        "fuel_by_application": fuel_by_app,
        "fuel_dependency_by_region": fuel_by_region,
        "summary_leaders": pd.concat(
            [
                highest_consuming.assign(leader_metric="Highest Energy-Consuming Fuel"),
                most_frequent.assign(leader_metric="Most Frequently Reported Fuel"),
            ],
            ignore_index=True,
        ),
    }


def _canonical_facility_attributes(df: pd.DataFrame) -> pd.DataFrame:
    """Return exactly one canonical attribute row per facility_id using its latest reporting year."""
    return (
        df.sort_values(["reporting_year", "energy_mmbtu"], ascending=[False, False])
        .drop_duplicates(subset=["facility_id"], keep="first")[
            [
                "facility_id",
                "facility_name",
                "state_code",
                "city_display",
                "primary_title",
                "sector_name",
            ]
        ]
        .copy()
    )


def run_facility_intelligence(
    df: pd.DataFrame, *, latest_year_only: bool = True
) -> dict[str, pd.DataFrame]:
    """Module B: Facility consumption, Top/Bottom 10, multi-fuel usage, and fuel concentration (HHI).

    To prevent misleading comparisons across facilities that reported for different numbers of
    years, primary facility rankings also report active_years and provide latest-full-year scope.
    Every summary aggregates strictly by facility_id first so facilities whose name or NAICS
    changed between years are never double-counted.
    """
    latest_year = int(df["reporting_year"].max())
    scope_df = df[df["reporting_year"] == latest_year].copy() if latest_year_only else df.copy()
    scope_total = float(scope_df["energy_mmbtu"].sum())

    canon_all = _canonical_facility_attributes(df)
    fac_all = (
        df.groupby("facility_id", dropna=False)
        .agg(
            active_years=("reporting_year", "nunique"),
            distinct_fuels=("fuel_code", "nunique"),
            distinct_applications=("application_code", "nunique"),
            total_mmbtu=("energy_mmbtu", "sum"),
            total_gwh_t=("energy_gwh_t", "sum"),
            thermal_process_mmbtu=("thermal_process_mmbtu", "sum"),
        )
        .reset_index()
        .merge(canon_all, on="facility_id", how="left")
        .sort_values("total_mmbtu", ascending=False)
        .reset_index(drop=True)
    )
    fac_all["avg_annual_mmbtu"] = fac_all["total_mmbtu"] / fac_all["active_years"]
    fac_all["avg_annual_gwh_t"] = fac_all["total_gwh_t"] / fac_all["active_years"]
    all_total = float(fac_all["total_mmbtu"].sum())
    fac_all["share_pct"] = np.where(all_total > 0, fac_all["total_mmbtu"] / all_total * 100.0, 0.0)
    fac_all["rank"] = np.arange(1, len(fac_all) + 1)

    canon_scope = _canonical_facility_attributes(scope_df)
    fac_scope = (
        scope_df.groupby("facility_id", dropna=False)
        .agg(
            distinct_fuels=("fuel_code", "nunique"),
            distinct_applications=("application_code", "nunique"),
            total_mmbtu=("energy_mmbtu", "sum"),
            total_gwh_t=("energy_gwh_t", "sum"),
            thermal_process_mmbtu=("thermal_process_mmbtu", "sum"),
        )
        .reset_index()
        .merge(canon_scope, on="facility_id", how="left")
        .sort_values("total_mmbtu", ascending=False)
        .reset_index(drop=True)
    )
    fac_scope["reporting_year_scope"] = latest_year if latest_year_only else "All Years"
    fac_scope["share_pct"] = np.where(
        scope_total > 0, fac_scope["total_mmbtu"] / scope_total * 100.0, 0.0
    )
    fac_scope["rank"] = np.arange(1, len(fac_scope) + 1)

    # Fuel dependency & Herfindahl-Hirschman Index (HHI) per facility across all scope data
    fac_fuel = (
        scope_df.groupby(["facility_id", "facility_name", "fuel_code", "fuel_name"])["energy_mmbtu"]
        .sum()
        .reset_index()
    )
    fac_totals = fac_fuel.groupby("facility_id")["energy_mmbtu"].transform("sum")
    fac_fuel["fuel_dependency_pct"] = np.where(
        fac_totals > 0, fac_fuel["energy_mmbtu"] / fac_totals * 100.0, 0.0
    )
    fac_fuel["energy_gwh_t"] = mmbtu_to_gwh_thermal(fac_fuel["energy_mmbtu"])

    hhi = (
        fac_fuel.assign(sq_share=lambda d: (d["fuel_dependency_pct"] / 100.0) ** 2)
        .groupby(["facility_id", "facility_name"])
        .agg(
            fuel_count=("fuel_code", "nunique"),
            dominant_fuel_share_pct=("fuel_dependency_pct", "max"),
            fuel_hhi=("sq_share", "sum"),
            facility_total_mmbtu=("energy_mmbtu", "sum"),
        )
        .reset_index()
    )
    dominant_names = (
        fac_fuel.sort_values("energy_mmbtu", ascending=False)
        .drop_duplicates(subset=["facility_id"])[["facility_id", "fuel_name"]]
        .rename(columns={"fuel_name": "dominant_fuel"})
    )
    hhi = hhi.merge(dominant_names, on="facility_id", how="left").sort_values(
        "facility_total_mmbtu", ascending=False
    )

    top_10 = fac_scope.head(10).copy()
    bottom_10 = fac_scope.sort_values("total_mmbtu", ascending=True).head(10).copy()
    multi_fuel = fac_scope[fac_scope["distinct_fuels"] > 1].copy()

    return {
        "facility_summary_all_years": fac_all,
        "facility_summary_latest_year": fac_scope,
        "top_10_facilities": top_10,
        "bottom_10_facilities": bottom_10,
        "multi_fuel_facilities": multi_fuel,
        "facility_fuel_dependency": fac_fuel,
        "facility_fuel_concentration": hhi,
    }


def run_application_intelligence(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Module C: Industrial application (prime mover) rankings, fuel mix, and geo/facility links."""
    total_mmbtu = float(df["energy_mmbtu"].sum())
    by_app = _aggregate_with_share(
        df, ["application_code", "application_name", "application_group"], total_mmbtu=total_mmbtu
    )

    app_fuel = (
        df.groupby(["application_name", "fuel_code", "fuel_name", "fuel_category"], dropna=False)[
            "energy_mmbtu"
        ]
        .sum()
        .reset_index()
        .sort_values(["application_name", "energy_mmbtu"], ascending=[True, False])
    )
    app_totals = app_fuel.groupby("application_name")["energy_mmbtu"].transform("sum")
    app_fuel["share_within_application_pct"] = np.where(
        app_totals > 0, app_fuel["energy_mmbtu"] / app_totals * 100.0, 0.0
    )
    app_fuel["energy_gwh_t"] = mmbtu_to_gwh_thermal(app_fuel["energy_mmbtu"])

    app_geo = (
        df.groupby(["application_name", "state_code", "state_name"], dropna=False)["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
    )
    app_geo["energy_gwh_t"] = mmbtu_to_gwh_thermal(app_geo["energy_mmbtu"])

    return {
        "by_application": by_app,
        "application_fuel_mix": app_fuel,
        "application_by_state": app_geo,
    }


def run_geographic_intelligence(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Module D: Country, region, state, and city thermal energy intelligence + verified coordinates."""
    total_mmbtu = float(df["energy_mmbtu"].sum())
    by_country = _aggregate_with_share(df, ["country"], total_mmbtu=total_mmbtu)
    by_region = _aggregate_with_share(
        df, ["census_region_code", "census_region_name"], total_mmbtu=total_mmbtu
    )
    by_state = _aggregate_with_share(
        df, ["state_code", "state_name", "census_region_name"], total_mmbtu=total_mmbtu
    )

    verified_city_df = df[df["city"].notna()].copy()
    by_city = _aggregate_with_share(
        verified_city_df, ["state_code", "state_name", "city"], total_mmbtu=total_mmbtu
    )

    state_fuel = (
        df.groupby(["state_code", "state_name", "fuel_category"], dropna=False)["energy_mmbtu"]
        .sum()
        .reset_index()
    )
    st_totals = state_fuel.groupby("state_code")["energy_mmbtu"].transform("sum")
    state_fuel["state_fuel_share_pct"] = np.where(
        st_totals > 0, state_fuel["energy_mmbtu"] / st_totals * 100.0, 0.0
    )
    state_fuel["energy_gwh_t"] = mmbtu_to_gwh_thermal(state_fuel["energy_mmbtu"])

    # Verified facility spatial coordinates (never fabricate missing lat/lon)
    coord_df = df[df["has_verified_coordinates"]].copy()
    canon_geo = coord_df.sort_values(
        ["reporting_year", "energy_mmbtu"], ascending=[False, False]
    ).drop_duplicates(subset=["facility_id"], keep="first")[
        [
            "facility_id",
            "facility_name",
            "state_code",
            "state_name",
            "city",
            "primary_title",
            "latitude",
            "longitude",
        ]
    ]
    fac_geo = (
        coord_df.groupby("facility_id", dropna=False)
        .agg(
            total_mmbtu=("energy_mmbtu", "sum"),
            total_gwh_t=("energy_gwh_t", "sum"),
            distinct_fuels=("fuel_code", "nunique"),
        )
        .reset_index()
        .merge(canon_geo, on="facility_id", how="left")
        .sort_values("total_mmbtu", ascending=False)
        .reset_index(drop=True)
    )

    return {
        "by_country": by_country,
        "by_region": by_region,
        "by_state": by_state,
        "by_city": by_city,
        "state_fuel_preferences": state_fuel,
        "verified_facility_coordinates": fac_geo,
    }


def run_primary_title_intelligence(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Module E: Source-defined Primary Title (NAICS industry classification) intelligence."""
    total_mmbtu = float(df["energy_mmbtu"].sum())
    by_title = _aggregate_with_share(
        df, ["naics_code", "primary_title", "industry_sector_group"], total_mmbtu=total_mmbtu
    )
    by_sector_group = _aggregate_with_share(df, ["industry_sector_group"], total_mmbtu=total_mmbtu)

    title_fuel = (
        df.groupby(["primary_title", "fuel_category"], dropna=False)["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
    )
    title_fuel["energy_gwh_t"] = mmbtu_to_gwh_thermal(title_fuel["energy_mmbtu"])

    title_app = (
        df.groupby(["primary_title", "application_name"], dropna=False)["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
    )
    title_app["energy_gwh_t"] = mmbtu_to_gwh_thermal(title_app["energy_mmbtu"])

    title_geo = (
        df.groupby(["primary_title", "state_code"], dropna=False)["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
    )

    return {
        "by_primary_title": by_title,
        "by_industry_sector_group": by_sector_group,
        "primary_title_by_fuel": title_fuel,
        "primary_title_by_application": title_app,
        "primary_title_by_state": title_geo,
    }


def run_comparative_intelligence(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Module F: Cross-dimensional pivot matrices (MMBtu) for heatmaps and comparisons."""
    top_25_facs = df.groupby("facility_name")["energy_mmbtu"].sum().nlargest(25).index.tolist()
    top_15_titles = df.groupby("primary_title")["energy_mmbtu"].sum().nlargest(15).index.tolist()
    top_15_states = df.groupby("state_code")["energy_mmbtu"].sum().nlargest(15).index.tolist()

    fuel_vs_app = df.pivot_table(
        index="fuel_category",
        columns="application_name",
        values="energy_mmbtu",
        aggfunc="sum",
        fill_value=0.0,
    )
    fuel_vs_facility_top25 = df[df["facility_name"].isin(top_25_facs)].pivot_table(
        index="facility_name",
        columns="fuel_category",
        values="energy_mmbtu",
        aggfunc="sum",
        fill_value=0.0,
    )
    facility_vs_app_top25 = df[df["facility_name"].isin(top_25_facs)].pivot_table(
        index="facility_name",
        columns="application_name",
        values="energy_mmbtu",
        aggfunc="sum",
        fill_value=0.0,
    )
    geo_vs_fuel_top15 = df[df["state_code"].isin(top_15_states)].pivot_table(
        index="state_code",
        columns="fuel_category",
        values="energy_mmbtu",
        aggfunc="sum",
        fill_value=0.0,
    )
    title_vs_fuel_top15 = df[df["primary_title"].isin(top_15_titles)].pivot_table(
        index="primary_title",
        columns="fuel_category",
        values="energy_mmbtu",
        aggfunc="sum",
        fill_value=0.0,
    )
    title_vs_app_top15 = df[df["primary_title"].isin(top_15_titles)].pivot_table(
        index="primary_title",
        columns="application_name",
        values="energy_mmbtu",
        aggfunc="sum",
        fill_value=0.0,
    )

    return {
        "fuel_vs_application": fuel_vs_app,
        "facility_vs_fuel_top25": fuel_vs_facility_top25,
        "facility_vs_application_top25": facility_vs_app_top25,
        "state_vs_fuel_top15": geo_vs_fuel_top15,
        "primary_title_vs_fuel_top15": title_vs_fuel_top15,
        "primary_title_vs_application_top15": title_vs_app_top15,
    }


def run_temporal_intelligence(monthly_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Module H: Yearly, monthly, quarterly, and seasonal thermal energy consumption trends."""
    valid = monthly_df[monthly_df["energy_mmbtu"].notna()].copy()
    total_mmbtu = float(valid["energy_mmbtu"].sum())

    by_year = (
        valid.groupby("reporting_year", dropna=False)
        .agg(
            facility_count=("facility_id", "nunique"),
            total_mmbtu=("energy_mmbtu", "sum"),
            total_gwh_t=("energy_gwh_t", "sum"),
        )
        .reset_index()
        .sort_values("reporting_year")
    )
    by_year["yoy_change_pct"] = by_year["total_mmbtu"].pct_change() * 100.0

    by_month = (
        valid.groupby(["reporting_year", "reporting_month", "reporting_date"], dropna=False)
        .agg(
            facility_count=("facility_id", "nunique"),
            total_mmbtu=("energy_mmbtu", "sum"),
            total_gwh_t=("energy_gwh_t", "sum"),
        )
        .reset_index()
        .sort_values("reporting_date")
    )

    by_quarter = (
        valid.groupby(["reporting_year", "reporting_quarter"], dropna=False)
        .agg(total_mmbtu=("energy_mmbtu", "sum"), total_gwh_t=("energy_gwh_t", "sum"))
        .reset_index()
        .sort_values(["reporting_year", "reporting_quarter"])
    )

    season_order = ["Winter", "Spring", "Summer", "Fall"]
    by_season = (
        valid.groupby("season", dropna=False)
        .agg(total_mmbtu=("energy_mmbtu", "sum"), total_gwh_t=("energy_gwh_t", "sum"))
        .reset_index()
    )
    by_season["share_pct"] = np.where(
        total_mmbtu > 0, by_season["total_mmbtu"] / total_mmbtu * 100.0, 0.0
    )
    by_season["season"] = pd.Categorical(by_season["season"], categories=season_order, ordered=True)
    by_season = by_season.sort_values("season").reset_index(drop=True)

    fuel_yearly = (
        valid.groupby(["reporting_year", "fuel_category"], dropna=False)
        .agg(total_mmbtu=("energy_mmbtu", "sum"), total_gwh_t=("energy_gwh_t", "sum"))
        .reset_index()
        .sort_values(["reporting_year", "total_mmbtu"], ascending=[True, False])
    )

    app_yearly = (
        valid.groupby(["reporting_year", "application_name"], dropna=False)
        .agg(total_mmbtu=("energy_mmbtu", "sum"), total_gwh_t=("energy_gwh_t", "sum"))
        .reset_index()
        .sort_values(["reporting_year", "total_mmbtu"], ascending=[True, False])
    )

    region_yearly = (
        valid.groupby(["reporting_year", "census_region_name"], dropna=False)
        .agg(total_mmbtu=("energy_mmbtu", "sum"), total_gwh_t=("energy_gwh_t", "sum"))
        .reset_index()
        .sort_values(["reporting_year", "total_mmbtu"], ascending=[True, False])
    )

    return {
        "by_year": by_year,
        "by_month": by_month,
        "by_quarter": by_quarter,
        "by_season": by_season,
        "fuel_trends_yearly": fuel_yearly,
        "application_trends_yearly": app_yearly,
        "region_trends_yearly": region_yearly,
    }


def compute_all_kpis(annual_df: pd.DataFrame) -> dict[str, Any]:
    """Compute all 20 Energy, Distribution, and Comparative KPIs with explicit denominators."""
    total_mmbtu = float(annual_df["energy_mmbtu"].sum())
    total_gwh_t = float(annual_df["energy_gwh_t"].sum())
    total_thermal_process_mmbtu = float(annual_df["thermal_process_mmbtu"].sum())
    total_elec_fuel_mmbtu = float(annual_df["elec_fuel_mmbtu"].sum())

    fac_totals = annual_df.groupby("facility_id")["energy_mmbtu"].sum().sort_values(ascending=False)
    total_facilities = int(fac_totals.shape[0])
    avg_facility_mmbtu = total_mmbtu / total_facilities if total_facilities > 0 else 0.0
    median_facility_mmbtu = float(fac_totals.median()) if total_facilities > 0 else 0.0

    fuel_totals = (
        annual_df.groupby(["fuel_code", "fuel_name"])["energy_mmbtu"]
        .sum()
        .sort_values(ascending=False)
    )
    app_totals = (
        annual_df.groupby(["application_code", "application_name"])["energy_mmbtu"]
        .sum()
        .sort_values(ascending=False)
    )
    state_totals = (
        annual_df.groupby(["state_code", "state_name"])["energy_mmbtu"]
        .sum()
        .sort_values(ascending=False)
    )
    title_totals = (
        annual_df.groupby("primary_title")["energy_mmbtu"].sum().sort_values(ascending=False)
    )
    fac_named = (
        annual_df.groupby(["facility_id", "facility_name"])["energy_mmbtu"]
        .sum()
        .sort_values(ascending=False)
    )

    top10_fac_mmbtu = float(fac_totals.head(10).sum())
    top10_fuel_mmbtu = float(fuel_totals.head(10).sum())

    return {
        "scope": "U.S. Industrial Facilities (EIA Sectors 6 & 7, 2022-2024)",
        "total_records": int(len(annual_df)),
        "total_mmbtu": total_mmbtu,
        "total_gwh_t": total_gwh_t,
        "total_thermal_process_mmbtu": total_thermal_process_mmbtu,
        "total_elec_allocated_mmbtu": total_elec_fuel_mmbtu,
        "direct_thermal_share_pct": (
            (total_thermal_process_mmbtu / total_mmbtu * 100.0) if total_mmbtu > 0 else 0.0
        ),
        "total_facilities": total_facilities,
        "avg_facility_mmbtu": avg_facility_mmbtu,
        "avg_facility_gwh_t": mmbtu_to_gwh_thermal(avg_facility_mmbtu),
        "median_facility_mmbtu": median_facility_mmbtu,
        "median_facility_gwh_t": mmbtu_to_gwh_thermal(median_facility_mmbtu),
        "total_fuel_categories": int(annual_df["fuel_category"].nunique()),
        "total_fuel_types": int(annual_df["fuel_code"].nunique()),
        "total_applications": int(annual_df["application_code"].nunique()),
        "total_states": int(annual_df["state_code"].nunique()),
        "total_verified_cities": int(annual_df["city"].dropna().nunique()),
        "total_primary_titles": int(annual_df["primary_title"].nunique()),
        "highest_consuming_fuel": f"{fuel_totals.index[0][1]} ({fuel_totals.index[0][0]})",
        "highest_consuming_fuel_mmbtu": float(fuel_totals.iloc[0]),
        "highest_consuming_fuel_share_pct": float(fuel_totals.iloc[0] / total_mmbtu * 100.0),
        "highest_consuming_facility": f"{fac_named.index[0][1]} (ID {fac_named.index[0][0]})",
        "highest_consuming_facility_mmbtu": float(fac_named.iloc[0]),
        "highest_consuming_application": app_totals.index[0][1],
        "highest_consuming_application_share_pct": float(app_totals.iloc[0] / total_mmbtu * 100.0),
        "highest_consuming_state": f"{state_totals.index[0][1]} ({state_totals.index[0][0]})",
        "highest_consuming_state_share_pct": float(state_totals.iloc[0] / total_mmbtu * 100.0),
        "highest_consuming_primary_title": str(title_totals.index[0]),
        "highest_consuming_primary_title_share_pct": float(
            title_totals.iloc[0] / total_mmbtu * 100.0
        ),
        "top_10_facilities_mmbtu": top10_fac_mmbtu,
        "top_10_facilities_share_pct": (
            (top10_fac_mmbtu / total_mmbtu * 100.0) if total_mmbtu > 0 else 0.0
        ),
        "top_10_fuels_mmbtu": top10_fuel_mmbtu,
        "top_10_fuels_share_pct": (
            (top10_fuel_mmbtu / total_mmbtu * 100.0) if total_mmbtu > 0 else 0.0
        ),
    }
