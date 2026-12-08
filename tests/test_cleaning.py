"""Unit tests for data cleaning, enrichment, and deduplication (src/cleaning/cleaner.py)."""

import math

import numpy as np
import pandas as pd

from src.cleaning.cleaner import clean_and_standardize
from src.energy.conversion import MMBTU_TO_GWH_THERMAL


def _make_sample_inputs():
    eia923 = pd.DataFrame(
        [
            {
                "plant_id": 101,
                "plant_name": "  Alpha   Paper Mill ",
                "operator_name": "Alpha Corp",
                "plant_state": "la",
                "census_region": "wsc",
                "nerc_region": "serc",
                "naics_code": "322130",
                "sector_name": "Industrial NAICS Cogen",
                "combined_heat_and_power_plant": "Y",
                "reported_prime_mover": "st",
                "reported_fuel_type_code": "ng",
                "physical_unit_label": "Mcf",
                "total_fuel_consumption_quantity": 100_000,
                "total_fuel_consumption_mmbtu": 100_000.0,
                "elec_fuel_consumption_mmbtu": 40_000.0,
                "net_generation_megawatthours": 4_000.0,
                "tot_mmbtu_january": 100_000.0,
                "quantity_january": 100_000.0,
                "year": 2024,
                "source_file": "test.xlsx",
            },
            # Duplicate of row 0
            {
                "plant_id": 101,
                "plant_name": "Alpha Paper Mill",
                "operator_name": "Alpha Corp",
                "plant_state": "LA",
                "census_region": "WSC",
                "nerc_region": "SERC",
                "naics_code": "322130",
                "sector_name": "Industrial NAICS Cogen",
                "combined_heat_and_power_plant": "Y",
                "reported_prime_mover": "ST",
                "reported_fuel_type_code": "NG",
                "physical_unit_label": "Mcf",
                "total_fuel_consumption_quantity": 100_000,
                "total_fuel_consumption_mmbtu": 100_000.0,
                "elec_fuel_consumption_mmbtu": 40_000.0,
                "net_generation_megawatthours": 4_000.0,
                "tot_mmbtu_january": 100_000.0,
                "quantity_january": 100_000.0,
                "year": 2024,
                "source_file": "test.xlsx",
            },
            # Non-combustion solar row (should be excluded and audited)
            {
                "plant_id": 102,
                "plant_name": "Beta Solar Plant",
                "operator_name": "Beta LLC",
                "plant_state": "CA",
                "census_region": "PACC",
                "nerc_region": "WECC",
                "naics_code": "325110",
                "sector_name": "Industrial NAICS Non-Cogen",
                "combined_heat_and_power_plant": "N",
                "reported_prime_mover": "PV",
                "reported_fuel_type_code": "SUN",
                "physical_unit_label": np.nan,
                "total_fuel_consumption_quantity": 0,
                "total_fuel_consumption_mmbtu": 5_000.0,
                "elec_fuel_consumption_mmbtu": 5_000.0,
                "net_generation_megawatthours": 500.0,
                "tot_mmbtu_january": 5_000.0,
                "quantity_january": 0.0,
                "year": 2024,
                "source_file": "test.xlsx",
            },
            # Non-industrial Electric Utility row (should be excluded by scope)
            {
                "plant_id": 999,
                "plant_name": "Utility Power Station",
                "operator_name": "Power Utility",
                "plant_state": "TX",
                "census_region": "WSC",
                "nerc_region": "TRE",
                "naics_code": "22",
                "sector_name": "Electric Utility",
                "combined_heat_and_power_plant": "N",
                "reported_prime_mover": "ST",
                "reported_fuel_type_code": "BIT",
                "physical_unit_label": "tons",
                "total_fuel_consumption_quantity": 50_000,
                "total_fuel_consumption_mmbtu": 1_000_000.0,
                "elec_fuel_consumption_mmbtu": 1_000_000.0,
                "net_generation_megawatthours": 100_000.0,
                "tot_mmbtu_january": 1_000_000.0,
                "quantity_january": 50_000.0,
                "year": 2024,
                "source_file": "test.xlsx",
            },
        ]
    )
    eia860 = pd.DataFrame(
        [
            {
                "plant_code": 101,
                "city": "BATON ROUGE",
                "county": "EAST BATON ROUGE",
                "zip": 70805,
                "latitude": 30.4515,
                "longitude": -91.1871,
            }
        ]
    )
    naics = pd.DataFrame(
        [
            {"2022_naics_us_code": "322", "2022_naics_us_title": "Paper Manufacturing"},
            {"2022_naics_us_code": "322130", "2022_naics_us_title": "Paperboard Mills"},
        ]
    )
    return eia923, eia860, naics


def test_cleaning_dedup_scope_and_enrichment():
    """Cleaning filters industrial scope, deduplicates, excludes non-combustion, and enriches titles/geo."""
    eia923, eia860, naics = _make_sample_inputs()
    res = clean_and_standardize(eia923, eia860, naics)

    assert len(res.annual_df) == 1
    row = res.annual_df.iloc[0]
    assert row["facility_name"] == "Alpha Paper Mill"
    assert row["state_code"] == "LA"
    assert row["state_name"] == "Louisiana"
    assert row["city"] == "Baton Rouge"
    assert row["fuel_name"] == "Natural Gas"
    assert row["application_name"] == "Steam Turbine / Boiler System (ST)"
    assert row["primary_title"] == "Paperboard Mills"
    assert math.isclose(row["energy_gwh_t"], 100_000.0 * MMBTU_TO_GWH_THERMAL, rel_tol=1e-12)
    assert math.isclose(row["thermal_process_mmbtu"], 60_000.0, rel_tol=1e-12)

    qr = res.quality_report
    assert qr["raw_total_rows"] == 4
    assert qr["industrial_scope_rows"] == 3
    assert qr["duplicate_rows_removed"] == 1
    assert qr["excluded_non_combustion_rows"] == 1
