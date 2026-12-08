"""Unit tests for Pandera schema validation (src/validation/schemas.py)."""

import pandas as pd
import pandera.errors
import pytest

from src.energy.conversion import MMBTU_TO_GWH_THERMAL
from src.validation.schemas import (
    AnnualCombustionSchema,
    MonthlyCombustionSchema,
    validate_datasets,
)


def _valid_annual_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "source_record_id": "2024-101-ST-NG",
                "reporting_year": 2024,
                "facility_id": 101,
                "facility_name": "Alpha Paper Mill",
                "sector_name": "Industrial NAICS Cogen",
                "naics_code": "322130",
                "primary_title": "Paperboard Mills",
                "application_code": "ST",
                "application_name": "Steam Turbine / Boiler System (ST)",
                "fuel_code": "NG",
                "fuel_name": "Natural Gas",
                "fuel_category": "Natural Gas",
                "country": "United States",
                "state_code": "LA",
                "original_energy_unit": "MMBtu",
                "energy_mmbtu": 100_000.0,
                "energy_gwh_t": 100_000.0 * MMBTU_TO_GWH_THERMAL,
                "is_energy_converted": True,
            }
        ]
    )


def _valid_monthly_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "monthly_record_id": "2024-101-ST-NG-M01",
                "source_record_id": "2024-101-ST-NG",
                "reporting_year": 2024,
                "reporting_month": 1,
                "reporting_quarter": "Q1",
                "season": "Winter",
                "facility_id": 101,
                "fuel_code": "NG",
                "application_code": "ST",
                "energy_mmbtu": 10_000.0,
                "energy_gwh_t": 10_000.0 * MMBTU_TO_GWH_THERMAL,
            }
        ]
    )


def test_valid_datasets_pass_pandera():
    """Valid annual and monthly DataFrames pass Pandera schema validation."""
    a, m = validate_datasets(_valid_annual_df(), _valid_monthly_df())
    assert len(a) == 1
    assert len(m) == 1


def test_invalid_conversion_fails_pandera():
    """Mismatched MMBtu vs GWh_t fails Pandera cross-column check."""
    bad = _valid_annual_df()
    bad["energy_gwh_t"] = 999.0
    with pytest.raises(pandera.errors.SchemaErrors):
        AnnualCombustionSchema.validate(bad, lazy=True)


def test_non_combustion_fuel_fails_pandera():
    """Non-combustion fuel code SUN fails Pandera domain check."""
    bad = _valid_annual_df()
    bad["fuel_code"] = "SUN"
    with pytest.raises(pandera.errors.SchemaErrors):
        AnnualCombustionSchema.validate(bad, lazy=True)


def test_invalid_month_fails_pandera():
    """Month out of range [1, 12] fails MonthlyCombustionSchema."""
    bad_m = _valid_monthly_df()
    bad_m["reporting_month"] = 13
    with pytest.raises(pandera.errors.SchemaErrors):
        MonthlyCombustionSchema.validate(bad_m, lazy=True)
