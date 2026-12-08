"""Generate analytical tables, Power BI exports, and Markdown reports from staged data."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


from src.cleaning import clean_and_standardize
from src.config import load_settings
from src.database import build_star_schema_tables, load_to_duckdb, verify_sql_python_parity
from src.ingestion import ingest_eia_dataset
from src.reporting import export_powerbi_and_tables, generate_all_markdown_reports
from src.validation import validate_datasets

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    settings = load_settings()
    paths = settings["resolved_paths"]

    ing = ingest_eia_dataset(settings, use_interim_cache=True)
    cl = clean_and_standardize(
        ing.eia923_raw,
        ing.eia860_plant,
        ing.naics_titles,
        industrial_sectors=settings["cleaning"]["industrial_sectors"],
        exclude_non_combustion_fuels=settings["energy"]["exclude_non_combustion_fuels"],
    )
    annual_df, monthly_df = validate_datasets(cl.annual_df, cl.monthly_df)

    tables = build_star_schema_tables(annual_df, monthly_df, ing.metadata_logs)
    db_path = os.getenv("LOCAL_DUCKDB_PATH", str(paths["processed_dir"] / "combustion_iq.duckdb"))
    load_to_duckdb(tables, db_path, settings["project_root"] / "sql")
    parity = verify_sql_python_parity(db_path, annual_df)

    exports = export_powerbi_and_tables(
        annual_df,
        monthly_df,
        tables,
        paths["powerbi_data_dir"],
        paths["tables_dir"],
    )
    reports = generate_all_markdown_reports(
        annual_df, monthly_df, cl.quality_report, parity, paths["reports_dir"]
    )
    logger.info(
        "Exported %d Power BI files, %d summary tables, and %d reports.",
        len(exports["powerbi_files"]),
        len(exports["table_files"]),
        len(reports),
    )


if __name__ == "__main__":
    main()
