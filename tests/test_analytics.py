"""Unit tests for analytical modules A-H and statistical suite (Modules G)."""

import math

import pandas as pd

from src.analytics import (
    compute_all_kpis,
    run_application_intelligence,
    run_comparative_intelligence,
    run_facility_intelligence,
    run_fuel_intelligence,
    run_geographic_intelligence,
    run_primary_title_intelligence,
    run_temporal_intelligence,
)
from src.energy.conversion import MMBTU_TO_GWH_THERMAL
from src.statistics import compute_concentration_and_pareto, compute_descriptive_statistics


def _sample_cleaned_df():
    rows = [
        {
            "source_record_id": "2024-1-ST-NG",
            "reporting_year": 2024,
            "facility_id": 1,
            "facility_name": "Plant Alpha",
            "sector_name": "Industrial NAICS Cogen",
            "naics_code": "325110",
            "primary_title": "Petrochemical Manufacturing",
            "industry_sector_group": "325 - Chemical Manufacturing",
            "application_code": "ST",
            "application_name": "Steam Turbine / Boiler System (ST)",
            "application_group": "Steam & Boiler Systems",
            "fuel_code": "NG",
            "fuel_name": "Natural Gas",
            "fuel_category": "Natural Gas",
            "country": "United States",
            "census_region_code": "WSC",
            "census_region_name": "West South Central",
            "state_code": "TX",
            "state_name": "Texas",
            "city": "Houston",
            "city_display": "Houston",
            "latitude": 29.76,
            "longitude": -95.36,
            "has_verified_coordinates": True,
            "energy_mmbtu": 600_000.0,
            "energy_gwh_t": 600_000.0 * MMBTU_TO_GWH_THERMAL,
            "elec_fuel_mmbtu": 200_000.0,
            "thermal_process_mmbtu": 400_000.0,
            "net_generation_mwh": 20_000.0,
        },
        {
            "source_record_id": "2024-1-GT-OG",
            "reporting_year": 2024,
            "facility_id": 1,
            "facility_name": "Plant Alpha",
            "sector_name": "Industrial NAICS Cogen",
            "naics_code": "325110",
            "primary_title": "Petrochemical Manufacturing",
            "industry_sector_group": "325 - Chemical Manufacturing",
            "application_code": "GT",
            "application_name": "Combustion Gas Turbine (GT)",
            "application_group": "Gas Turbines",
            "fuel_code": "OG",
            "fuel_name": "Other Process Gas",
            "fuel_category": "Process & Other Gases",
            "country": "United States",
            "census_region_code": "WSC",
            "census_region_name": "West South Central",
            "state_code": "TX",
            "state_name": "Texas",
            "city": "Houston",
            "city_display": "Houston",
            "latitude": 29.76,
            "longitude": -95.36,
            "has_verified_coordinates": True,
            "energy_mmbtu": 200_000.0,
            "energy_gwh_t": 200_000.0 * MMBTU_TO_GWH_THERMAL,
            "elec_fuel_mmbtu": 100_000.0,
            "thermal_process_mmbtu": 100_000.0,
            "net_generation_mwh": 10_000.0,
        },
        {
            "source_record_id": "2024-2-ST-BLQ",
            "reporting_year": 2024,
            "facility_id": 2,
            "facility_name": "Plant Beta",
            "sector_name": "Industrial NAICS Non-Cogen",
            "naics_code": "322130",
            "primary_title": "Paperboard Mills",
            "industry_sector_group": "322 - Paper Manufacturing",
            "application_code": "ST",
            "application_name": "Steam Turbine / Boiler System (ST)",
            "application_group": "Steam & Boiler Systems",
            "fuel_code": "BLQ",
            "fuel_name": "Black Liquor",
            "fuel_category": "Biomass",
            "country": "United States",
            "census_region_code": "SAT",
            "census_region_name": "South Atlantic",
            "state_code": "GA",
            "state_name": "Georgia",
            "city": "Savannah",
            "city_display": "Savannah",
            "latitude": 32.08,
            "longitude": -81.09,
            "has_verified_coordinates": True,
            "energy_mmbtu": 200_000.0,
            "energy_gwh_t": 200_000.0 * MMBTU_TO_GWH_THERMAL,
            "elec_fuel_mmbtu": 50_000.0,
            "thermal_process_mmbtu": 150_000.0,
            "net_generation_mwh": 5_000.0,
        },
    ]
    return pd.DataFrame(rows)


def test_kpis_and_analytics_modules_parity():
    """All analytical modules aggregate consistently to 1,000,000 MMBtu total."""
    df = _sample_cleaned_df()
    kpis = compute_all_kpis(df)
    assert math.isclose(kpis["total_mmbtu"], 1_000_000.0)
    assert math.isclose(kpis["total_gwh_t"], 1_000_000.0 * MMBTU_TO_GWH_THERMAL)
    assert kpis["total_facilities"] == 2
    assert math.isclose(kpis["avg_facility_mmbtu"], 500_000.0)

    fuel_res = run_fuel_intelligence(df)
    assert math.isclose(fuel_res["by_fuel"]["share_pct"].sum(), 100.0)
    assert fuel_res["by_fuel"].iloc[0]["fuel_code"] == "NG"

    fac_res = run_facility_intelligence(df, latest_year_only=True)
    assert fac_res["top_10_facilities"].iloc[0]["facility_id"] == 1
    assert len(fac_res["multi_fuel_facilities"]) == 1

    app_res = run_application_intelligence(df)
    assert app_res["by_application"].iloc[0]["application_code"] == "ST"
    assert math.isclose(app_res["by_application"]["share_pct"].sum(), 100.0)

    geo_res = run_geographic_intelligence(df)
    assert geo_res["by_state"].iloc[0]["state_code"] == "TX"
    assert math.isclose(geo_res["by_city"]["total_mmbtu"].sum(), 1_000_000.0)

    pt_res = run_primary_title_intelligence(df)
    assert pt_res["by_primary_title"].iloc[0]["primary_title"] == "Petrochemical Manufacturing"

    comp_res = run_comparative_intelligence(df)
    assert math.isclose(comp_res["fuel_vs_application"].values.sum(), 1_000_000.0)

    monthly = df.assign(
        monthly_record_id=df["source_record_id"] + "-M01",
        reporting_month=1,
        reporting_quarter="Q1",
        season="Winter",
        reporting_date=pd.Timestamp("2024-01-01"),
    )
    temp_res = run_temporal_intelligence(monthly)
    assert math.isclose(temp_res["by_year"].iloc[0]["total_mmbtu"], 1_000_000.0)


def test_statistical_calculations():
    """Descriptive statistics and concentration metrics match expected analytical properties."""
    df = _sample_cleaned_df()
    desc = compute_descriptive_statistics(df["energy_mmbtu"])
    assert desc["count"] == 3
    assert math.isclose(desc["mean_mmbtu"], 1_000_000.0 / 3.0)
    assert math.isclose(desc["median_mmbtu"], 200_000.0)

    fac_df = (
        df.groupby("facility_id")["energy_mmbtu"]
        .sum()
        .reset_index()
        .rename(columns={"energy_mmbtu": "total_mmbtu"})
    )
    pareto = compute_concentration_and_pareto(fac_df)
    assert pareto["summary"]["total_facilities"] == 2
    assert 0.0 <= pareto["summary"]["gini_coefficient"] <= 1.0
