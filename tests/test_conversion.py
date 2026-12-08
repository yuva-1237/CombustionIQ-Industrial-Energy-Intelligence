"""Unit tests for the thermal energy conversion engine (src/energy/conversion.py)."""

import math

import numpy as np
import pandas as pd
import pytest

from src.energy.conversion import (
    GWH_THERMAL_TO_MMBTU,
    MMBTU_TO_GWH_THERMAL,
    EnergyConversionError,
    calculate_conversion_summary,
    gwh_thermal_to_mmbtu,
    mmbtu_to_gwh_thermal,
    normalize_energy_units,
    validate_energy_values,
)


def test_mmbtu_to_gwh_thermal_prompt_example():
    """Verify exact documented example: 100,000 MMBtu -> 29.3071 GWh_t."""
    result = mmbtu_to_gwh_thermal(100_000)
    assert math.isclose(result, 29.3071, rel_tol=1e-12, abs_tol=1e-12)


def test_gwh_thermal_to_mmbtu_scalar():
    """Verify reverse conversion: 1 GWh_t -> 3412.142 MMBtu."""
    result = gwh_thermal_to_mmbtu(1.0)
    assert math.isclose(result, GWH_THERMAL_TO_MMBTU, rel_tol=1e-12)


def test_round_trip_conversion_precision():
    """Round-trip conversion preserves numerical precision within reciprocal constant tolerance."""
    original = np.array([1.0, 1_000.0, 100_000.0, 12_345_678.9])
    gwh = mmbtu_to_gwh_thermal(original)
    recovered = gwh_thermal_to_mmbtu(gwh)
    # 0.000293071 * 3412.142 = 0.999999868082 (relative error ~1.3e-7)
    assert np.allclose(recovered, original, rtol=1e-6)


def test_zero_and_missing_values_preserved():
    """Zero stays zero; missing values remain NaN (never converted to zero)."""
    series = pd.Series([0.0, 100_000.0, np.nan, None], dtype=object)
    converted = mmbtu_to_gwh_thermal(series)
    assert converted.iloc[0] == 0.0
    assert math.isclose(converted.iloc[1], 29.3071, rel_tol=1e-12)
    assert pd.isna(converted.iloc[2])
    assert pd.isna(converted.iloc[3])


def test_negative_and_invalid_inputs_rejected():
    """Negative values, booleans, infinities, and non-numeric strings are rejected."""
    with pytest.raises(EnergyConversionError, match="negative"):
        mmbtu_to_gwh_thermal(-50.0)

    with pytest.raises(EnergyConversionError, match="Boolean"):
        mmbtu_to_gwh_thermal(True)

    with pytest.raises(EnergyConversionError, match="Non-numeric"):
        mmbtu_to_gwh_thermal("not_a_number")

    with pytest.raises(EnergyConversionError, match="non-finite"):
        mmbtu_to_gwh_thermal(np.inf)


def test_negative_allowed_when_explicitly_documented():
    """Documented negative adjustments succeed only when allow_negative=True."""
    assert math.isclose(
        mmbtu_to_gwh_thermal(-100_000, allow_negative=True), -29.3071, rel_tol=1e-12
    )


def test_presentation_rounding_optional():
    """Precision is preserved by default; rounding is applied only when requested."""
    raw = mmbtu_to_gwh_thermal(123_456.789)
    rounded = mmbtu_to_gwh_thermal(123_456.789, round_digits=2)
    assert raw != rounded
    assert rounded == round(123_456.789 * MMBTU_TO_GWH_THERMAL, 2)


def test_validate_energy_values_summary():
    """Validation report counts valid, missing, negative, and out-of-range observations."""
    res = validate_energy_values([10.0, np.nan, -5.0, 100.0], allow_negative=False, min_value=0.0)
    assert not res.is_valid
    assert res.total_count == 4
    assert res.valid_count == 3
    assert res.missing_count == 1
    assert res.negative_count == 1


def test_normalize_energy_units_and_double_conversion_guard():
    """Heterogeneous units normalize cleanly and double conversion is blocked."""
    df = pd.DataFrame(
        {
            "facility": ["A", "B", "C", "D"],
            "val": [100_000.0, 29.3071, 1_000_000_000.0, np.nan],
            "unit": ["MMBtu", "GWh_t", "Btu", "MMBtu"],
        }
    )
    norm = normalize_energy_units(df, value_col="val", unit_col="unit")
    assert math.isclose(norm.loc[0, "energy_mmbtu"], 100_000.0, rel_tol=1e-9)
    assert math.isclose(norm.loc[1, "energy_mmbtu"], 100_000.0, rel_tol=1e-5)
    assert math.isclose(norm.loc[2, "energy_mmbtu"], 1_000.0, rel_tol=1e-9)
    assert pd.isna(norm.loc[3, "energy_mmbtu"])
    assert pd.isna(norm.loc[3, "energy_gwh_t"])
    assert norm["is_energy_converted"].all()

    with pytest.raises(EnergyConversionError, match="double conversion"):
        normalize_energy_units(norm, value_col="energy_mmbtu")


def test_normalize_verifies_existing_gwh_column():
    """Existing source GWh_t column is verified rather than blindly overwritten."""
    df = pd.DataFrame(
        {
            "val": [100_000.0, 200_000.0],
            "unit": ["MMBtu", "MMBtu"],
            "src_gwh": [29.3071, 58.6142],
        }
    )
    norm = normalize_energy_units(df, value_col="val", unit_col="unit", source_gwh_col="src_gwh")
    assert (norm["gwh_t_source"] == "verified_source").all()

    bad_df = pd.DataFrame(
        {
            "val": [100_000.0],
            "unit": ["MMBtu"],
            "src_gwh": [999.0],
        }
    )
    with pytest.raises(EnergyConversionError, match="disagrees"):
        normalize_energy_units(bad_df, value_col="val", unit_col="unit", source_gwh_col="src_gwh")


def test_calculate_conversion_summary():
    """Summary returns verified totals and near-zero discrepancy."""
    df = pd.DataFrame({"energy_mmbtu": [100_000.0, 200_000.0, np.nan]})
    df["energy_gwh_t"] = mmbtu_to_gwh_thermal(df["energy_mmbtu"])
    summary = calculate_conversion_summary(df)
    assert summary["total_records"] == 3
    assert summary["valid_mmbtu_records"] == 2
    assert summary["missing_mmbtu_records"] == 1
    assert math.isclose(summary["total_mmbtu"], 300_000.0, rel_tol=1e-12)
    assert math.isclose(summary["total_gwh_t"], 87.9213, rel_tol=1e-12)
    assert summary["relative_discrepancy"] < 1e-12
