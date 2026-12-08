"""Master end-to-end orchestration pipeline for CombustionIQ."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.cleaning import clean_and_standardize
from src.config import load_settings
from src.database import (
    build_star_schema_tables,
    load_to_duckdb,
    load_to_postgres,
    verify_sql_python_parity,
)
from src.ingestion import ingest_eia_dataset
from src.reporting import export_powerbi_and_tables, generate_all_markdown_reports
from src.validation import validate_datasets
from src.visualization import generate_all_visualizations

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def run_full_pipeline(
    *, refresh_interim: bool = False, skip_charts: bool = False, target_db: str = "duckdb"
) -> None:
    """Execute the full CombustionIQ data engineering, SQL, visualization, and reporting pipeline."""
    settings = load_settings()
    paths = settings["resolved_paths"]
    for key in (
        "processed_dir",
        "sample_dir",
        "charts_dir",
        "tables_dir",
        "interactive_dir",
        "reports_dir",
        "powerbi_data_dir",
    ):
        paths[key].mkdir(parents=True, exist_ok=True)

    logger.info("1/6 Ingesting Form EIA-923, Form EIA-860, and Census NAICS 2022...")
    ing = ingest_eia_dataset(settings, use_interim_cache=not refresh_interim)

    logger.info("2/6 Cleaning, enriching, and converting MMBtu -> GWh_t...")
    cl = clean_and_standardize(
        ing.eia923_raw,
        ing.eia860_plant,
        ing.naics_titles,
        industrial_sectors=settings["cleaning"]["industrial_sectors"],
        exclude_non_combustion_fuels=settings["energy"]["exclude_non_combustion_fuels"],
    )

    logger.info("3/6 Validating datasets with Pandera schemas...")
    annual_df, monthly_df = validate_datasets(cl.annual_df, cl.monthly_df)

    # Stage Parquet & CSV outputs + reproducible real sample
    annual_df.to_parquet(
        paths["processed_dir"] / "industrial_combustion_annual.parquet", index=False
    )
    annual_df.to_csv(paths["processed_dir"] / "industrial_combustion_annual.csv", index=False)
    monthly_df.to_parquet(
        paths["processed_dir"] / "industrial_combustion_monthly.parquet", index=False
    )
    monthly_df.to_csv(paths["processed_dir"] / "industrial_combustion_monthly.csv", index=False)
    annual_df.head(50).to_csv(paths["sample_dir"] / "industrial_combustion_sample.csv", index=False)

    logger.info("4/6 Building SQL warehouse and verifying SQL/Python parity...")
    tables = build_star_schema_tables(annual_df, monthly_df, ing.metadata_logs)
    sql_dir = settings["project_root"] / "sql"
    db_path = os.getenv("LOCAL_DUCKDB_PATH", str(paths["processed_dir"] / "combustion_iq.duckdb"))
    load_to_duckdb(tables, db_path, sql_dir)
    parity = verify_sql_python_parity(db_path, annual_df)
    if not parity["all_passed"]:
        raise RuntimeError(f"SQL/Python parity verification failed: {parity}")

    if target_db in {"postgres", "both"}:
        db_url = os.getenv("DATABASE_URL")
        if not db_url:
            raise OSError("DATABASE_URL must be set to load PostgreSQL.")
        load_to_postgres(tables, db_url, sql_dir)

    if not skip_charts:
        logger.info("5/6 Generating static PNG charts and interactive HTML visualizations...")
        generate_all_visualizations(
            annual_df,
            monthly_df,
            paths["charts_dir"],
            paths["interactive_dir"],
            dpi=int(settings["visualization"]["dpi"]),
        )

    logger.info("6/6 Exporting Power BI datasets, analytical tables, and Markdown reports...")
    export_powerbi_and_tables(
        annual_df, monthly_df, tables, paths["powerbi_data_dir"], paths["tables_dir"]
    )
    generate_all_markdown_reports(
        annual_df, monthly_df, cl.quality_report, parity, paths["reports_dir"]
    )
    logger.info("CombustionIQ pipeline completed successfully!")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full CombustionIQ analytics pipeline.")
    parser.add_argument(
        "--refresh-interim",
        action="store_true",
        help="Re-read raw Excel workbooks instead of interim cache.",
    )
    parser.add_argument("--skip-charts", action="store_true", help="Skip chart rendering.")
    parser.add_argument("--target-db", choices=["duckdb", "postgres", "both"], default="duckdb")
    args = parser.parse_args()
    run_full_pipeline(
        refresh_interim=args.refresh_interim, skip_charts=args.skip_charts, target_db=args.target_db
    )


if __name__ == "__main__":
    main()
