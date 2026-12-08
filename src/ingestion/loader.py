"""Multi-format data ingestion and EIA-923 / EIA-860 / NAICS loading for CombustionIQ."""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class IngestionResult:
    """Container holding ingested raw DataFrames and source audit metadata."""

    eia923_raw: pd.DataFrame
    eia860_plant: pd.DataFrame
    naics_titles: pd.DataFrame
    metadata_logs: list[dict[str, Any]] = field(default_factory=list)


def normalize_column_names(columns: list[Any] | pd.Index) -> list[str]:
    """Standardize raw header names into clean snake_case identifiers."""
    cleaned: list[str] = []
    seen: dict[str, int] = {}
    for col in columns:
        text = str(col).replace("\n", " ").replace("\r", " ").strip()
        text = text.lower()
        for ch in ["(", ")", "[", "]", "/", "-", ".", ",", ":"]:
            text = text.replace(ch, " ")
        parts = [p for p in text.split() if p]
        name = "_".join(parts) if parts else "unnamed"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        cleaned.append(name)
    return cleaned


def detect_encoding(file_path: Path, sample_bytes: int = 65_536) -> str:
    """Detect text file encoding using BOM inspection and UTF-8 / Latin-1 fallback."""
    raw = file_path.read_bytes()[:sample_bytes]
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            raw.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue
    return "latin-1"


def compute_sha256(file_path: Path, chunk_size: int = 1_048_576) -> str:
    """Compute SHA-256 checksum for source file provenance."""
    digest = hashlib.sha256()
    with file_path.open("rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def load_tabular_file(
    file_path: str | Path,
    *,
    sheet_name: str | int | None = 0,
    header: int = 0,
    chunksize: int | None = None,
    normalize_cols: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load CSV, XLSX, XLS, XLSB, JSON, or Parquet with automatic format detection and metadata logging."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {path}")

    ext = path.suffix.lower()
    encoding: str | None = None

    if ext == ".csv":
        encoding = detect_encoding(path)
        if chunksize:
            chunks = pd.read_csv(path, encoding=encoding, chunksize=chunksize, low_memory=False)
            df = pd.concat(chunks, ignore_index=True)
        else:
            df = pd.read_csv(path, encoding=encoding, low_memory=False)
    elif ext in {".xlsx", ".xls", ".xlsb"}:
        engine = "pyxlsb" if ext == ".xlsb" else ("openpyxl" if ext == ".xlsx" else None)
        df = pd.read_excel(path, sheet_name=sheet_name, header=header, engine=engine)
    elif ext == ".json":
        encoding = detect_encoding(path)
        df = pd.read_json(path, encoding=encoding)
    elif ext == ".parquet":
        df = pd.read_parquet(path)
    else:
        raise ValueError(f"Unsupported file format {ext!r} for {path}")

    if normalize_cols:
        df.columns = normalize_column_names(df.columns)

    meta = {
        "file_name": path.name,
        "file_path": str(path),
        "format": ext.lstrip("."),
        "encoding": encoding or "binary",
        "file_size_bytes": path.stat().st_size,
        "sha256": compute_sha256(path),
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "ingested_at_utc": datetime.now(UTC).isoformat(),
    }
    return df, meta


def _find_eia923_schedule_file(raw_dir: Path, year: int) -> Path:
    """Locate the EIA-923 Schedules 2-5 Excel workbook for a reporting year."""
    year_dir = raw_dir / f"eia_{year}"
    candidates = sorted(year_dir.glob("EIA923_Schedules_2_3_4_5_*.xlsx"))
    if not candidates:
        raise FileNotFoundError(
            f"Could not find EIA-923 Schedule 2-5 workbook in {year_dir}. "
            "Run scripts/download_data.py first."
        )
    return candidates[0]


def ingest_eia_dataset(
    settings: dict[str, Any], *, use_interim_cache: bool = True
) -> IngestionResult:
    """Ingest multi-year Form EIA-923, Form EIA-860 Plant metadata, and Census 2022 NAICS Titles."""
    paths = settings["resolved_paths"]
    raw_dir: Path = paths["raw_dir"]
    interim_dir: Path = paths["interim_dir"]
    years: list[int] = settings["project"]["reporting_years"]
    eia923_cfg = settings["data_sources"]["eia923"]
    eia860_cfg = settings["data_sources"]["eia860"]
    naics_path = settings["project_root"] / settings["data_sources"]["naics"]["local_path"]

    interim_dir.mkdir(parents=True, exist_ok=True)
    cache_923 = interim_dir / "eia923_raw.parquet"
    cache_860 = interim_dir / "eia860_plant.parquet"

    logs: list[dict[str, Any]] = []

    if use_interim_cache and cache_923.exists() and cache_860.exists():
        logger.info("Loading cached interim Parquet tables from %s", interim_dir)
        eia923_raw = pd.read_parquet(cache_923)
        eia860_plant = pd.read_parquet(cache_860)
        logs.append(
            {
                "dataset_role": "eia923_interim_cache",
                "file_name": cache_923.name,
                "file_path": str(cache_923),
                "format": "parquet",
                "row_count": int(len(eia923_raw)),
                "column_count": int(len(eia923_raw.columns)),
                "ingested_at_utc": datetime.now(UTC).isoformat(),
            }
        )
    else:
        yearly_frames: list[pd.DataFrame] = []
        for yr in years:
            wb_path = _find_eia923_schedule_file(raw_dir, yr)
            logger.info("Loading Form EIA-923 (%s) from %s", yr, wb_path.name)
            df_yr, meta_yr = load_tabular_file(
                wb_path,
                sheet_name=eia923_cfg["sheet_name"],
                header=int(eia923_cfg["header_row"]),
                normalize_cols=True,
            )
            meta_yr["dataset_role"] = f"eia923_{yr}"
            meta_yr["reporting_year"] = yr
            df_yr["source_file"] = wb_path.name
            yearly_frames.append(df_yr)
            logs.append(meta_yr)

        eia923_raw = pd.concat(yearly_frames, ignore_index=True)

        # Load Form EIA-860 Plant metadata (City, County, Zip, Lat/Lon, Primary Purpose NAICS)
        plant_path = raw_dir / "eia_2024" / "2___Plant_Y2024.xlsx"
        if not plant_path.exists():
            candidates = sorted(raw_dir.glob("**/2___Plant_Y*.xlsx"))
            if not candidates:
                raise FileNotFoundError(f"EIA-860 Plant workbook not found under {raw_dir}")
            plant_path = candidates[0]

        logger.info("Loading Form EIA-860 Plant metadata from %s", plant_path.name)
        eia860_plant, meta_plant = load_tabular_file(
            plant_path,
            sheet_name=eia860_cfg["plant_sheet"],
            header=int(eia860_cfg["plant_header_row"]),
            normalize_cols=True,
        )
        meta_plant["dataset_role"] = "eia860_plant_2024"
        logs.append(meta_plant)

        # Coerce mixed object columns to string before caching to Parquet
        for frame, out_path in [(eia923_raw, cache_923), (eia860_plant, cache_860)]:
            cache_df = frame.copy()
            for col in cache_df.select_dtypes(include=["object", "string"]).columns:
                cache_df[col] = (
                    cache_df[col]
                    .where(cache_df[col].notna(), None)
                    .map(lambda v: str(v) if v is not None else None)
                )
            cache_df.to_parquet(out_path, index=False)

    # Load Census 2022 NAICS Code -> Title table
    logger.info("Loading Census 2022 NAICS Title table from %s", naics_path.name)
    naics_titles, meta_naics = load_tabular_file(
        naics_path, sheet_name=0, header=0, normalize_cols=True
    )
    meta_naics["dataset_role"] = "census_naics_2022"
    logs.append(meta_naics)

    return IngestionResult(
        eia923_raw=eia923_raw,
        eia860_plant=eia860_plant,
        naics_titles=naics_titles,
        metadata_logs=logs,
    )
