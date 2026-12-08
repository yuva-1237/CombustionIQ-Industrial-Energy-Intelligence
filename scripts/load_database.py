"""Load CombustionIQ star-schema warehouse into DuckDB (local) and/or PostgreSQL."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from src.config import load_settings
from src.database import (
    build_star_schema_tables,
    load_to_duckdb,
    load_to_postgres,
    verify_sql_python_parity,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load CombustionIQ SQL warehouse.")
    parser.add_argument(
        "--target",
        choices=["duckdb", "postgres", "both"],
        default="duckdb",
        help="Target database engine (default: duckdb local verification warehouse).",
    )
    args = parser.parse_args()

    settings = load_settings()
    processed_dir = settings["resolved_paths"]["processed_dir"]
    sql_dir = settings["project_root"] / "sql"

    annual_df = pd.read_parquet(processed_dir / "industrial_combustion_annual.parquet")
    monthly_df = pd.read_parquet(processed_dir / "industrial_combustion_monthly.parquet")

    tables = build_star_schema_tables(annual_df, monthly_df)

    if args.target in {"duckdb", "both"}:
        duckdb_path = Path_from_env = os.getenv(
            "LOCAL_DUCKDB_PATH", str(processed_dir / "combustion_iq.duckdb")
        )
        load_to_duckdb(tables, Path_from_env, sql_dir)
        parity = verify_sql_python_parity(duckdb_path, annual_df)
        logger.info("SQL/Python Parity Verification:\n%s", json.dumps(parity, indent=2))
        if not parity["all_passed"]:
            raise RuntimeError("SQL/Python parity check failed!")

    if args.target in {"postgres", "both"}:
        db_url = os.getenv("DATABASE_URL")
        if not db_url:
            raise OSError("DATABASE_URL is required when --target postgres or both is used.")
        load_to_postgres(tables, db_url, sql_dir)


if __name__ == "__main__":
    main()
