"""Pandera data validation schemas and cross-field integrity checks."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pandera.pandas as pa

from src.energy.conversion import MMBTU_TO_GWH_THERMAL

AnnualCombustionSchema = pa.DataFrameSchema(
    columns={
        "source_record_id": pa.Column(str, nullable=False, unique=True),
        "reporting_year": pa.Column("Int64", checks=pa.Check.in_range(2010, 2030), nullable=False),
        "facility_id": pa.Column("Int64", checks=pa.Check.gt(0), nullable=False),
        "facility_name": pa.Column(str, nullable=False),
        "sector_name": pa.Column(
            str,
            checks=pa.Check.isin(["Industrial NAICS Cogen", "Industrial NAICS Non-Cogen"]),
            nullable=False,
        ),
        "naics_code": pa.Column(str, nullable=False),
        "primary_title": pa.Column(str, nullable=False),
        "application_code": pa.Column(str, nullable=False),
        "application_name": pa.Column(str, nullable=False),
        "fuel_code": pa.Column(
            str,
            checks=pa.Check.notin(["SUN", "WND", "WAT", "GEO", "MWH"]),
            nullable=False,
        ),
        "fuel_name": pa.Column(str, nullable=False),
        "fuel_category": pa.Column(str, nullable=False),
        "country": pa.Column(str, checks=pa.Check.eq("United States"), nullable=False),
        "state_code": pa.Column(str, checks=pa.Check.str_length(2, 2), nullable=False),
        "original_energy_unit": pa.Column(str, checks=pa.Check.eq("MMBtu"), nullable=False),
        "energy_mmbtu": pa.Column(float, checks=pa.Check.gt(0.0), nullable=False),
        "energy_gwh_t": pa.Column(float, checks=pa.Check.gt(0.0), nullable=False),
        "is_energy_converted": pa.Column(bool, checks=pa.Check.eq(True), nullable=False),
    },
    checks=[
        pa.Check(
            lambda df: np.allclose(
                df["energy_gwh_t"],
                df["energy_mmbtu"] * MMBTU_TO_GWH_THERMAL,
                rtol=1e-9,
                atol=1e-9,
            ),
            error="energy_gwh_t must equal energy_mmbtu * 0.000293071",
        )
    ],
    strict=False,
    coerce=True,
)


MonthlyCombustionSchema = pa.DataFrameSchema(
    columns={
        "monthly_record_id": pa.Column(str, nullable=False, unique=True),
        "source_record_id": pa.Column(str, nullable=False),
        "reporting_year": pa.Column("Int64", checks=pa.Check.in_range(2010, 2030), nullable=False),
        "reporting_month": pa.Column(int, checks=pa.Check.in_range(1, 12), nullable=False),
        "reporting_quarter": pa.Column(
            str, checks=pa.Check.isin(["Q1", "Q2", "Q3", "Q4"]), nullable=False
        ),
        "season": pa.Column(
            str, checks=pa.Check.isin(["Winter", "Spring", "Summer", "Fall"]), nullable=False
        ),
        "facility_id": pa.Column("Int64", checks=pa.Check.gt(0), nullable=False),
        "fuel_code": pa.Column(str, nullable=False),
        "application_code": pa.Column(str, nullable=False),
        "energy_mmbtu": pa.Column(float, checks=pa.Check.ge(0.0), nullable=True),
        "energy_gwh_t": pa.Column(float, checks=pa.Check.ge(0.0), nullable=True),
    },
    strict=False,
    coerce=True,
)


def validate_datasets(
    annual_df: pd.DataFrame, monthly_df: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate annual and monthly combustion DataFrames against Pandera schemas."""
    validated_annual = AnnualCombustionSchema.validate(annual_df, lazy=True)
    validated_monthly = MonthlyCombustionSchema.validate(monthly_df, lazy=True)
    return validated_annual, validated_monthly
