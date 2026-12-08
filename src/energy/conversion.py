"""Thermal energy unit conversion and validation engine for CombustionIQ.

Important domain distinction:
- MMBtu: Million British Thermal Units (thermal fuel heat content / heat input).
- GWh_t (GWhₜ): Gigawatt-hours of *thermal* energy, NOT electrical energy (GWh_e).
- Conversion constants follow international standard International Table (IT) Btu:
    1 MMBtu = 0.000293071 GWh_t
    1 GWh_t = 3412.142 MMBtu
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, overload

import numpy as np
import pandas as pd

MMBTU_TO_GWH_THERMAL: float = 0.000293071
GWH_THERMAL_TO_MMBTU: float = 3412.142

# Supported thermal energy unit aliases -> multiplier to convert 1 unit into MMBtu.
# Note: Only thermal energy units belong here; electrical units are intentionally excluded
# unless explicitly tagged as thermal (e.g., GWh_t / MWh_t).
UNIT_TO_MMBTU_FACTORS: dict[str, float] = {
    "mmbtu": 1.0,
    "mmbtu_it": 1.0,
    "btu": 1e-6,
    "kbtu": 1e-3,
    "mbtu": 1e-3,  # standard U.S. EIA/ASHRAE thousand Btu (M = 1,000)
    "dekatherm": 1.0,
    "dth": 1.0,
    "therm": 0.1,
    "therms": 0.1,
    "gwh_t": GWH_THERMAL_TO_MMBTU,
    "gwht": GWH_THERMAL_TO_MMBTU,
    "gwh_thermal": GWH_THERMAL_TO_MMBTU,
    "mwh_t": GWH_THERMAL_TO_MMBTU / 1000.0,
    "mwht": GWH_THERMAL_TO_MMBTU / 1000.0,
    "mwh_thermal": GWH_THERMAL_TO_MMBTU / 1000.0,
    "kwh_t": GWH_THERMAL_TO_MMBTU / 1_000_000.0,
    "kwht": GWH_THERMAL_TO_MMBTU / 1_000_000.0,
    "gj": 0.94781712,  # 1 GJ = 0.94781712 MMBtu (IT)
    "mj": 0.00094781712,
    "tj": 947.81712,
}


class EnergyConversionError(ValueError):
    """Raised when energy values or units fail validation or risk double conversion."""


@dataclass(frozen=True)
class EnergyValidationResult:
    """Structured outcome of validating a numeric energy sequence."""

    is_valid: bool
    total_count: int
    valid_count: int
    missing_count: int
    negative_count: int
    infinite_count: int
    out_of_range_count: int
    errors: list[str] = field(default_factory=list)


def _canonicalize_unit(unit: Any) -> str:
    """Normalize a unit label into a lowercase lookup token."""
    if unit is None or (isinstance(unit, float) and np.isnan(unit)):
        return ""
    token = str(unit).strip().lower()
    token = token.replace("ₜ", "_t").replace("-", "_").replace(" ", "_")
    while "__" in token:
        token = token.replace("__", "_")
    return token


def _to_numeric_array(
    values: int | float | Sequence[Any] | np.ndarray | pd.Series,
) -> tuple[np.ndarray, bool]:
    """Convert scalar or array-like input into a float64 array while rejecting booleans/bad strings."""
    is_scalar = np.isscalar(values) or values is None
    raw_seq = (
        [values]
        if is_scalar
        else list(values) if not isinstance(values, (np.ndarray, pd.Series)) else values
    )

    if isinstance(raw_seq, pd.Series):
        arr_obj = raw_seq.to_numpy(dtype=object)
    elif isinstance(raw_seq, np.ndarray):
        arr_obj = raw_seq.astype(object, copy=False)
    else:
        arr_obj = np.array(raw_seq, dtype=object)

    out = np.empty(len(arr_obj), dtype=np.float64)
    for idx, val in enumerate(arr_obj):
        if val is None or val is pd.NA:
            out[idx] = np.nan
        elif isinstance(val, bool):
            raise EnergyConversionError(
                f"Boolean value {val!r} at index {idx} is not a valid energy measurement."
            )
        elif isinstance(val, (int, float, np.number)):
            out[idx] = float(val)
        elif isinstance(val, str):
            stripped = val.strip()
            if stripped == "" or stripped.lower() in {"na", "n/a", "null", "none", "nan", "."}:
                out[idx] = np.nan
            else:
                try:
                    out[idx] = float(stripped)
                except ValueError as exc:
                    raise EnergyConversionError(
                        f"Non-numeric string {val!r} at index {idx} cannot be parsed as energy."
                    ) from exc
        else:
            try:
                out[idx] = float(val)
            except (TypeError, ValueError) as exc:
                raise EnergyConversionError(
                    f"Unsupported value {val!r} ({type(val).__name__}) at index {idx}."
                ) from exc

    return out, bool(is_scalar)


def validate_energy_values(
    values: int | float | Sequence[Any] | np.ndarray | pd.Series,
    *,
    allow_negative: bool = False,
    allow_missing: bool = True,
    min_value: float | None = None,
    max_value: float | None = None,
    raise_on_error: bool = False,
) -> EnergyValidationResult:
    """Validate energy values for type safety, missingness, finiteness, and physical bounds."""
    try:
        arr, _ = _to_numeric_array(values)
    except EnergyConversionError as exc:
        res = EnergyValidationResult(
            is_valid=False,
            total_count=1 if (np.isscalar(values) or values is None) else len(values),
            valid_count=0,
            missing_count=0,
            negative_count=0,
            infinite_count=0,
            out_of_range_count=0,
            errors=[str(exc)],
        )
        if raise_on_error:
            raise
        return res

    total_count = int(arr.size)
    missing_mask = np.isnan(arr)
    infinite_mask = np.isinf(arr)
    finite_mask = ~missing_mask & ~infinite_mask
    negative_mask = finite_mask & (arr < 0)

    out_of_range_mask = np.zeros(total_count, dtype=bool)
    if min_value is not None:
        out_of_range_mask |= finite_mask & (arr < min_value)
    if max_value is not None:
        out_of_range_mask |= finite_mask & (arr > max_value)

    missing_count = int(missing_mask.sum())
    infinite_count = int(infinite_mask.sum())
    negative_count = int(negative_mask.sum())
    out_of_range_count = int(out_of_range_mask.sum())
    valid_count = int(finite_mask.sum())

    errors: list[str] = []
    if not allow_missing and missing_count > 0:
        errors.append(f"Found {missing_count} missing energy value(s) when allow_missing=False.")
    if infinite_count > 0:
        errors.append(f"Found {infinite_count} non-finite (inf/-inf) energy value(s).")
    if not allow_negative and negative_count > 0:
        errors.append(f"Found {negative_count} negative energy value(s) when allow_negative=False.")
    if out_of_range_count > 0:
        errors.append(
            f"Found {out_of_range_count} energy value(s) outside allowed bounds "
            f"[{min_value}, {max_value}]."
        )

    result = EnergyValidationResult(
        is_valid=len(errors) == 0,
        total_count=total_count,
        valid_count=valid_count,
        missing_count=missing_count,
        negative_count=negative_count,
        infinite_count=infinite_count,
        out_of_range_count=out_of_range_count,
        errors=errors,
    )
    if raise_on_error and not result.is_valid:
        raise EnergyConversionError("; ".join(errors))
    return result


def _apply_linear_factor(
    values: int | float | Sequence[Any] | np.ndarray | pd.Series,
    factor: float,
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> float | np.ndarray | pd.Series:
    """Apply a linear thermal conversion factor while preserving missing values and structure."""
    arr, is_scalar = _to_numeric_array(values)
    validate_energy_values(
        arr,
        allow_negative=allow_negative,
        allow_missing=True,
        raise_on_error=True,
    )

    # Preserve NaN without coercing missing records to 0.
    converted = np.where(np.isnan(arr), np.nan, arr * factor)
    if round_digits is not None:
        converted = np.round(converted, decimals=round_digits)

    if is_scalar:
        val = float(converted[0])
        return val
    if isinstance(values, pd.Series):
        return pd.Series(converted, index=values.index, name=values.name, dtype="float64")
    return converted


@overload
def mmbtu_to_gwh_thermal(
    values: int | float,
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> float: ...


@overload
def mmbtu_to_gwh_thermal(
    values: pd.Series,
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> pd.Series: ...


@overload
def mmbtu_to_gwh_thermal(
    values: np.ndarray | Sequence[Any],
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> np.ndarray: ...


def mmbtu_to_gwh_thermal(
    values: int | float | Sequence[Any] | np.ndarray | pd.Series,
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> float | np.ndarray | pd.Series:
    """Convert Million British Thermal Units (MMBtu) to Gigawatt-hours thermal (GWh_t).

    Formula: GWh_t = MMBtu * 0.000293071
    """
    return _apply_linear_factor(
        values,
        MMBTU_TO_GWH_THERMAL,
        allow_negative=allow_negative,
        round_digits=round_digits,
    )


@overload
def gwh_thermal_to_mmbtu(
    values: int | float,
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> float: ...


@overload
def gwh_thermal_to_mmbtu(
    values: pd.Series,
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> pd.Series: ...


@overload
def gwh_thermal_to_mmbtu(
    values: np.ndarray | Sequence[Any],
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> np.ndarray: ...


def gwh_thermal_to_mmbtu(
    values: int | float | Sequence[Any] | np.ndarray | pd.Series,
    *,
    allow_negative: bool = False,
    round_digits: int | None = None,
) -> float | np.ndarray | pd.Series:
    """Convert Gigawatt-hours thermal (GWh_t) to Million British Thermal Units (MMBtu).

    Formula: MMBtu = GWh_t * 3412.142
    """
    return _apply_linear_factor(
        values,
        GWH_THERMAL_TO_MMBTU,
        allow_negative=allow_negative,
        round_digits=round_digits,
    )


def normalize_energy_units(
    df: pd.DataFrame,
    value_col: str,
    unit_col: str | None = None,
    *,
    default_unit: str = "MMBtu",
    source_gwh_col: str | None = None,
    mmbtu_out_col: str = "energy_mmbtu",
    gwh_out_col: str = "energy_gwh_t",
    original_value_col: str = "original_energy_value",
    original_unit_col: str = "original_energy_unit",
    converted_flag_col: str = "is_energy_converted",
    allow_negative: bool = False,
    gwh_verify_rel_tol: float = 1e-3,
) -> pd.DataFrame:
    """Normalize heterogeneous thermal energy columns into MMBtu and GWh_t without double conversion.

    Guards:
    1. If `converted_flag_col` is already True on any row, raises EnergyConversionError to
       prevent accidental double conversion.
    2. Preserves original value and original unit columns for full lineage.
    3. If `source_gwh_col` is already provided in the source dataset, verifies non-null source
       GWh_t values against `mmbtu_to_gwh_thermal(energy_mmbtu)` within `gwh_verify_rel_tol`
       and preserves verified source values instead of blindly re-converting.
    """
    if value_col not in df.columns:
        raise EnergyConversionError(f"Missing required energy value column: {value_col!r}")

    out = df.copy()

    if (
        converted_flag_col in out.columns
        and out[converted_flag_col].fillna(False).astype(bool).any()
    ):
        raise EnergyConversionError(
            f"Column {converted_flag_col!r} indicates rows were already converted; "
            "aborting to prevent double conversion."
        )

    raw_values, _ = _to_numeric_array(out[value_col])
    validate_energy_values(
        raw_values, allow_negative=allow_negative, allow_missing=True, raise_on_error=True
    )

    if unit_col and unit_col in out.columns:
        raw_units = out[unit_col].fillna(default_unit).astype(str)
    else:
        raw_units = pd.Series([default_unit] * len(out), index=out.index, dtype="object")

    canon_units = raw_units.map(_canonicalize_unit)
    unknown_units = sorted(set(canon_units) - set(UNIT_TO_MMBTU_FACTORS.keys()))
    if unknown_units:
        raise EnergyConversionError(
            f"Unsupported energy unit(s) encountered: {unknown_units}. "
            f"Supported units: {sorted(UNIT_TO_MMBTU_FACTORS.keys())}"
        )

    factors = canon_units.map(UNIT_TO_MMBTU_FACTORS).to_numpy(dtype=np.float64)
    mmbtu_values = np.where(np.isnan(raw_values), np.nan, raw_values * factors)
    computed_gwh_t = mmbtu_to_gwh_thermal(mmbtu_values, allow_negative=allow_negative)

    out[original_value_col] = raw_values
    out[original_unit_col] = raw_units.to_numpy()
    out[mmbtu_out_col] = mmbtu_values

    if source_gwh_col and source_gwh_col in out.columns:
        src_gwh, _ = _to_numeric_array(out[source_gwh_col])
        both_valid = ~np.isnan(src_gwh) & ~np.isnan(computed_gwh_t) & (computed_gwh_t > 0)
        if both_valid.any():
            rel_diff = (
                np.abs(src_gwh[both_valid] - computed_gwh_t[both_valid])
                / computed_gwh_t[both_valid]
            )
            max_rel_diff = float(rel_diff.max())
            if max_rel_diff > gwh_verify_rel_tol:
                raise EnergyConversionError(
                    f"Existing {source_gwh_col!r} disagrees with MMBtu->GWh_t conversion "
                    f"(max relative difference {max_rel_diff:.4%} > tolerance {gwh_verify_rel_tol:.4%})."
                )
        # Use verified source GWh_t where present, fill only missing rows from conversion
        out[gwh_out_col] = np.where(np.isnan(src_gwh), computed_gwh_t, src_gwh)
        out["gwh_t_source"] = np.where(np.isnan(src_gwh), "converted_from_mmbtu", "verified_source")
    else:
        out[gwh_out_col] = computed_gwh_t
        out["gwh_t_source"] = np.where(np.isnan(mmbtu_values), "missing", "converted_from_mmbtu")

    out[converted_flag_col] = True
    return out


def calculate_conversion_summary(
    df: pd.DataFrame,
    *,
    mmbtu_col: str = "energy_mmbtu",
    gwh_col: str = "energy_gwh_t",
) -> dict[str, Any]:
    """Compute aggregate thermal energy totals and cross-verify MMBtu <-> GWh_t parity."""
    if mmbtu_col not in df.columns or gwh_col not in df.columns:
        raise EnergyConversionError(f"DataFrame must contain both {mmbtu_col!r} and {gwh_col!r}.")

    mmbtu = pd.to_numeric(df[mmbtu_col], errors="coerce")
    gwh_t = pd.to_numeric(df[gwh_col], errors="coerce")

    total_mmbtu = float(mmbtu.sum(skipna=True))
    total_gwh_t = float(gwh_t.sum(skipna=True))
    expected_gwh_t = mmbtu_to_gwh_thermal(total_mmbtu)
    abs_diff = abs(total_gwh_t - expected_gwh_t)
    rel_diff = abs_diff / expected_gwh_t if expected_gwh_t > 0 else 0.0

    return {
        "total_records": int(len(df)),
        "valid_mmbtu_records": int(mmbtu.notna().sum()),
        "missing_mmbtu_records": int(mmbtu.isna().sum()),
        "valid_gwh_t_records": int(gwh_t.notna().sum()),
        "total_mmbtu": total_mmbtu,
        "total_gwh_t": total_gwh_t,
        "expected_gwh_t_from_total_mmbtu": expected_gwh_t,
        "conversion_factor_mmbtu_to_gwh_t": MMBTU_TO_GWH_THERMAL,
        "conversion_factor_gwh_t_to_mmbtu": GWH_THERMAL_TO_MMBTU,
        "absolute_discrepancy_gwh_t": abs_diff,
        "relative_discrepancy": rel_diff,
        "energy_type": "Thermal Energy (GWh_t, non-electrical)",
    }
