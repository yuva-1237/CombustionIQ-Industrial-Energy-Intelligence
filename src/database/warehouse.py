"""Star-schema builder, PostgreSQL/DuckDB loader, and SQL/Python parity verifier."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

logger = logging.getLogger(__name__)


@dataclass
class WarehouseTables:
    """Normalized dimension and fact tables matching sql/schema.sql."""

    dim_facility: pd.DataFrame
    dim_fuel: pd.DataFrame
    dim_application: pd.DataFrame
    dim_geography: pd.DataFrame
    dim_primary_title: pd.DataFrame
    fact_energy_consumption: pd.DataFrame
    data_ingestion_logs: pd.DataFrame


def build_star_schema_tables(
    annual_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    metadata_logs: list[dict[str, Any]] | None = None,
) -> WarehouseTables:
    """Transform cleaned CombustionIQ datasets into normalized star-schema dimension & fact tables."""
    # 1. dim_facility (canonical attributes from latest year per facility_id)
    dim_facility = (
        annual_df.sort_values(["reporting_year", "energy_mmbtu"], ascending=[False, False])
        .drop_duplicates(subset=["facility_id"], keep="first")[
            ["facility_id", "facility_name", "operator_name", "sector_name", "is_chp_facility"]
        ]
        .sort_values("facility_id")
        .reset_index(drop=True)
    )
    dim_facility["facility_id"] = dim_facility["facility_id"].astype("int64")

    # 2. dim_fuel
    dim_fuel = (
        annual_df[["fuel_code", "fuel_name", "fuel_category"]]
        .drop_duplicates(subset=["fuel_code"])
        .sort_values("fuel_code")
        .reset_index(drop=True)
    )
    dim_fuel.insert(0, "fuel_id", np.arange(1, len(dim_fuel) + 1, dtype=np.int32))

    # 3. dim_application
    dim_application = (
        annual_df[["application_code", "application_name", "application_group"]]
        .drop_duplicates(subset=["application_code"])
        .sort_values("application_code")
        .reset_index(drop=True)
    )
    dim_application.insert(
        0, "application_id", np.arange(1, len(dim_application) + 1, dtype=np.int32)
    )

    # 4. dim_geography (canonical per (country, state_code, city_display))
    geo_src = (
        annual_df.sort_values(
            ["reporting_year", "has_verified_coordinates"], ascending=[False, False]
        )
        .drop_duplicates(subset=["country", "state_code", "city_display"], keep="first")[
            [
                "country",
                "census_region_code",
                "census_region_name",
                "nerc_region_code",
                "state_code",
                "state_name",
                "county",
                "city",
                "city_display",
                "zip_code",
                "latitude",
                "longitude",
                "has_verified_coordinates",
            ]
        ]
        .sort_values(["state_code", "city_display"])
        .reset_index(drop=True)
    )
    geo_src.insert(0, "geography_id", np.arange(1, len(geo_src) + 1, dtype=np.int32))
    dim_geography = geo_src

    # 5. dim_primary_title
    dim_primary_title = (
        annual_df[["naics_code", "primary_title", "industry_sector_group"]]
        .drop_duplicates(subset=["naics_code"])
        .sort_values("naics_code")
        .reset_index(drop=True)
    )
    dim_primary_title.insert(
        0, "primary_title_id", np.arange(1, len(dim_primary_title) + 1, dtype=np.int32)
    )

    # 6. fact_energy_consumption (monthly grain)
    fact = monthly_df.copy()
    fact["facility_id"] = fact["facility_id"].astype("int64")
    fact = fact.merge(dim_fuel[["fuel_id", "fuel_code"]], on="fuel_code", how="left")
    fact = fact.merge(
        dim_application[["application_id", "application_code"]], on="application_code", how="left"
    )
    fact = fact.merge(
        dim_geography[["geography_id", "country", "state_code", "city_display"]],
        on=["country", "state_code", "city_display"],
        how="left",
    )
    fact = fact.merge(
        dim_primary_title[["primary_title_id", "naics_code"]], on="naics_code", how="left"
    )

    fact["original_energy_value"] = fact["energy_mmbtu"]
    fact["original_energy_unit"] = "MMBtu"
    fact = fact.sort_values(
        ["reporting_year", "reporting_month", "facility_id", "application_id", "fuel_id"]
    ).reset_index(drop=True)
    fact.insert(0, "fact_id", np.arange(1, len(fact) + 1, dtype=np.int64))

    fact_cols = [
        "fact_id",
        "monthly_record_id",
        "source_record_id",
        "facility_id",
        "fuel_id",
        "application_id",
        "geography_id",
        "primary_title_id",
        "reporting_year",
        "reporting_month",
        "reporting_quarter",
        "season",
        "reporting_date",
        "original_energy_value",
        "original_energy_unit",
        "energy_mmbtu",
        "energy_gwh_t",
    ]
    fact_energy = fact[fact_cols].copy()
    fact_energy["reporting_date"] = pd.to_datetime(fact_energy["reporting_date"]).dt.date

    # 7. data_ingestion_logs
    logs = metadata_logs or []
    log_rows = [
        {
            "log_id": idx + 1,
            "dataset_role": str(item.get("dataset_role", "unknown")),
            "file_name": str(item.get("file_name", "")),
            "file_format": str(item.get("format", "")),
            "row_count": int(item.get("row_count", 0)),
            "column_count": int(item.get("column_count", 0)),
            "sha256_hash": str(item.get("sha256", "")),
            "ingested_at_utc": str(item.get("ingested_at_utc", "")),
        }
        for idx, item in enumerate(logs)
    ]
    dim_logs = pd.DataFrame(
        log_rows,
        columns=[
            "log_id",
            "dataset_role",
            "file_name",
            "file_format",
            "row_count",
            "column_count",
            "sha256_hash",
            "ingested_at_utc",
        ],
    )

    return WarehouseTables(
        dim_facility=dim_facility,
        dim_fuel=dim_fuel,
        dim_application=dim_application,
        dim_geography=dim_geography,
        dim_primary_title=dim_primary_title,
        fact_energy_consumption=fact_energy,
        data_ingestion_logs=dim_logs,
    )


def _split_sql_statements(sql_text: str) -> list[str]:
    """Split a SQL script into executable statements, ignoring comment-only blocks."""
    statements: list[str] = []
    for chunk in sql_text.split(";"):
        lines = [line for line in chunk.splitlines() if not line.strip().startswith("--")]
        cleaned = "\n".join(lines).strip()
        if cleaned:
            statements.append(cleaned)
    return statements


def load_to_duckdb(
    tables: WarehouseTables,
    db_path: str | Path,
    sql_dir: str | Path,
) -> Path:
    """Create schema, populate all tables, and build indexes & views in DuckDB."""
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    if db_file.exists():
        db_file.unlink()

    sql_root = Path(sql_dir)
    con = duckdb.connect(str(db_file))
    try:
        # Execute schema.sql (strip PostgreSQL-only CASCADE on DROP TABLE for DuckDB compatibility)
        schema_sql = (sql_root / "schema.sql").read_text(encoding="utf-8").replace(" CASCADE", "")
        for stmt in _split_sql_statements(schema_sql):
            con.execute(stmt)

        # Insert in topological parent-before-child order
        ordered_tables = [
            ("dim_facility", tables.dim_facility),
            ("dim_fuel", tables.dim_fuel),
            ("dim_application", tables.dim_application),
            ("dim_geography", tables.dim_geography),
            ("dim_primary_title", tables.dim_primary_title),
            ("fact_energy_consumption", tables.fact_energy_consumption),
            ("data_ingestion_logs", tables.data_ingestion_logs),
        ]
        for table_name, df in ordered_tables:
            if len(df) == 0:
                continue
            con.register("_tmp_df", df)
            con.execute(f"INSERT INTO {table_name} SELECT * FROM _tmp_df")
            con.unregister("_tmp_df")

        for fname in ("indexes.sql", "views.sql"):
            script = (sql_root / fname).read_text(encoding="utf-8")
            for stmt in _split_sql_statements(script):
                con.execute(stmt)
    finally:
        con.close()

    logger.info("Loaded CombustionIQ star schema into DuckDB at %s", db_file)
    return db_file


def load_to_postgres(
    tables: WarehouseTables,
    database_url: str,
    sql_dir: str | Path,
) -> None:
    """Initialize PostgreSQL schema, bulk load star-schema tables, and create indexes & views."""
    sql_root = Path(sql_dir)
    engine = create_engine(database_url, future=True)

    with engine.begin() as conn:
        schema_sql = (sql_root / "schema.sql").read_text(encoding="utf-8")
        for stmt in _split_sql_statements(schema_sql):
            conn.execute(text(stmt))

    ordered_tables = [
        ("dim_facility", tables.dim_facility),
        ("dim_fuel", tables.dim_fuel),
        ("dim_application", tables.dim_application),
        ("dim_geography", tables.dim_geography),
        ("dim_primary_title", tables.dim_primary_title),
        ("fact_energy_consumption", tables.fact_energy_consumption),
        ("data_ingestion_logs", tables.data_ingestion_logs),
    ]
    for table_name, df in ordered_tables:
        if len(df) > 0:
            df.to_sql(
                table_name, engine, if_exists="append", index=False, method="multi", chunksize=2000
            )

    with engine.begin() as conn:
        for fname in ("indexes.sql", "views.sql"):
            script = (sql_root / fname).read_text(encoding="utf-8")
            for stmt in _split_sql_statements(script):
                conn.execute(text(stmt))

    logger.info("Loaded CombustionIQ star schema into PostgreSQL successfully.")


def verify_sql_python_parity(
    db_path: str | Path,
    annual_df: pd.DataFrame,
    rel_tol: float = 1e-9,
) -> dict[str, Any]:
    """Cross-verify SQL view aggregates against Python pandas computations."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        sql_totals = con.execute("""
            SELECT
                COUNT(DISTINCT facility_id) AS total_facilities,
                SUM(energy_mmbtu) AS total_mmbtu,
                SUM(energy_gwh_t) AS total_gwh_t
            FROM fact_energy_consumption
            WHERE energy_mmbtu IS NOT NULL
            """).fetchone()

        sql_fuel = con.execute(
            "SELECT fuel_code, total_mmbtu, share_pct FROM vw_fuel_consumption_summary ORDER BY total_mmbtu DESC"
        ).fetchdf()
        sql_app = con.execute(
            "SELECT application_code, total_mmbtu FROM vw_application_consumption_summary ORDER BY total_mmbtu DESC"
        ).fetchdf()
        sql_state = con.execute(
            "SELECT state_code, total_mmbtu FROM vw_geographic_state_summary ORDER BY total_mmbtu DESC"
        ).fetchdf()
        sql_pt = con.execute(
            "SELECT naics_code, total_mmbtu FROM vw_primary_title_summary ORDER BY total_mmbtu DESC"
        ).fetchdf()
    finally:
        con.close()

    py_total_mmbtu = float(annual_df["energy_mmbtu"].sum())
    py_total_gwh = float(annual_df["energy_gwh_t"].sum())
    py_facilities = int(annual_df["facility_id"].nunique())

    py_fuel = (
        annual_df.groupby("fuel_code")["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
        .reset_index(drop=True)
    )
    py_app = (
        annual_df.groupby("application_code")["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
        .reset_index(drop=True)
    )
    py_state = (
        annual_df.groupby("state_code")["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
        .reset_index(drop=True)
    )
    py_pt = (
        annual_df.groupby("naics_code")["energy_mmbtu"]
        .sum()
        .reset_index()
        .sort_values("energy_mmbtu", ascending=False)
        .reset_index(drop=True)
    )

    checks = {
        "facility_count_match": int(sql_totals[0]) == py_facilities,
        "total_mmbtu_rel_diff": abs(float(sql_totals[1]) - py_total_mmbtu) / py_total_mmbtu,
        "total_gwh_t_rel_diff": abs(float(sql_totals[2]) - py_total_gwh) / py_total_gwh,
        "fuel_max_rel_diff": float(
            (
                sql_fuel.merge(py_fuel, on="fuel_code")["total_mmbtu"]
                - sql_fuel.merge(py_fuel, on="fuel_code")["energy_mmbtu"]
            )
            .abs()
            .max()
            / py_total_mmbtu
        ),
        "app_max_rel_diff": float(
            (
                sql_app.merge(py_app, on="application_code")["total_mmbtu"]
                - sql_app.merge(py_app, on="application_code")["energy_mmbtu"]
            )
            .abs()
            .max()
            / py_total_mmbtu
        ),
        "state_max_rel_diff": float(
            (
                sql_state.merge(py_state, on="state_code")["total_mmbtu"]
                - sql_state.merge(py_state, on="state_code")["energy_mmbtu"]
            )
            .abs()
            .max()
            / py_total_mmbtu
        ),
        "primary_title_max_rel_diff": float(
            (
                sql_pt.merge(py_pt, on="naics_code")["total_mmbtu"]
                - sql_pt.merge(py_pt, on="naics_code")["energy_mmbtu"]
            )
            .abs()
            .max()
            / py_total_mmbtu
        ),
    }
    checks["all_passed"] = (
        checks["facility_count_match"]
        and checks["total_mmbtu_rel_diff"] <= rel_tol
        and checks["total_gwh_t_rel_diff"] <= rel_tol
        and checks["fuel_max_rel_diff"] <= rel_tol
        and checks["app_max_rel_diff"] <= rel_tol
        and checks["state_max_rel_diff"] <= rel_tol
        and checks["primary_title_max_rel_diff"] <= rel_tol
    )
    return checks
