"""Data ingestion package for CombustionIQ."""

from src.ingestion.loader import (
    IngestionResult,
    detect_encoding,
    ingest_eia_dataset,
    load_tabular_file,
    normalize_column_names,
)

__all__ = [
    "IngestionResult",
    "detect_encoding",
    "load_tabular_file",
    "normalize_column_names",
    "ingest_eia_dataset",
]
