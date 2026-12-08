"""Database schema, foreign-key integrity, and SQL/Python parity tests."""

import duckdb
import pandas as pd

from src.config import load_settings
from src.database import build_star_schema_tables, load_to_duckdb, verify_sql_python_parity
from src.energy.conversion import MMBTU_TO_GWH_THERMAL


def test_star_schema_creation_and_sql_parity(tmp_path):
    """Build DuckDB warehouse from sample data, check FK integrity, and assert SQL/Python parity."""
    annual = pd.DataFrame(
        [
            {
                "source_record_id": "2024-101-ST-NG",
                "reporting_year": 2024,
                "facility_id": 101,
                "facility_name": "Plant One",
                "operator_name": "Op One",
                "sector_name": "Industrial NAICS Cogen",
                "is_chp_facility": True,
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
                "nerc_region_code": "TRE",
                "state_code": "TX",
                "state_name": "Texas",
                "county": "Harris",
                "city": "Houston",
                "city_display": "Houston",
                "zip_code": "77001",
                "latitude": 29.76,
                "longitude": -95.36,
                "has_verified_coordinates": True,
                "energy_mmbtu": 500_000.0,
                "energy_gwh_t": 500_000.0 * MMBTU_TO_GWH_THERMAL,
            }
        ]
    )
    monthly = pd.DataFrame(
        [
            {
                "monthly_record_id": "2024-101-ST-NG-M01",
                "source_record_id": "2024-101-ST-NG",
                "reporting_year": 2024,
                "reporting_month": 1,
                "reporting_quarter": "Q1",
                "season": "Winter",
                "reporting_date": pd.Timestamp("2024-01-01"),
                "facility_id": 101,
                "fuel_code": "NG",
                "application_code": "ST",
                "country": "United States",
                "state_code": "TX",
                "city_display": "Houston",
                "naics_code": "325110",
                "energy_mmbtu": 500_000.0,
                "energy_gwh_t": 500_000.0 * MMBTU_TO_GWH_THERMAL,
            }
        ]
    )

    tables = build_star_schema_tables(annual, monthly)
    sql_dir = load_settings()["project_root"] / "sql"
    db_file = load_to_duckdb(tables, tmp_path / "test_iq.duckdb", sql_dir)

    parity = verify_sql_python_parity(db_file, annual)
    assert parity["all_passed"]

    con = duckdb.connect(str(db_file), read_only=True)
    try:
        # Verify analytical_queries.sql views execute without error
        assert con.execute("SELECT COUNT(*) FROM vw_fuel_consumption_summary").fetchone()[0] == 1
        assert (
            con.execute("SELECT COUNT(*) FROM vw_facility_consumption_ranking").fetchone()[0] == 1
        )
        assert con.execute("SELECT COUNT(*) FROM vw_monthly_energy_trends").fetchone()[0] == 1
    finally:
        con.close()
