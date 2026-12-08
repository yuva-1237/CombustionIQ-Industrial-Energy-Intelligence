"""Reproducible data acquisition script for CombustionIQ.

Downloads official U.S. EIA Form EIA-923 (2022-2024), Form EIA-860 (2024),
and U.S. Census Bureau 2022 NAICS Code/Title lookup tables.
"""

from __future__ import annotations

import logging
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)
HEADERS = {"User-Agent": "Mozilla/5.0 (CombustionIQ Data Pipeline)"}


def download_file(url: str, destination: Path, overwrite: bool = False) -> Path:
    """Download a file from an official HTTPS source if not already present."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not overwrite:
        logger.info("Using cached file: %s", destination)
        return destination

    logger.info("Downloading %s -> %s", url, destination)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=120) as resp:
        destination.write_bytes(resp.read())
    return destination


def extract_zip(zip_path: Path, target_dir: Path) -> None:
    """Extract a ZIP archive into target_dir if not already extracted."""
    target_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target_dir)
    logger.info("Extracted %s -> %s", zip_path.name, target_dir)


def main(overwrite: bool = False) -> None:
    """Download and extract all official source datasets defined in settings.yaml."""
    settings = load_settings()
    raw_dir: Path = settings["resolved_paths"]["raw_dir"]
    root: Path = settings["project_root"]

    for year, url in settings["data_sources"]["eia923"]["urls"].items():
        zip_dest = raw_dir / f"f923_{year}.zip"
        download_file(url, zip_dest, overwrite=overwrite)
        extract_zip(zip_dest, raw_dir / f"eia_{year}")

    eia860_url = settings["data_sources"]["eia860"]["url_2024"]
    eia860_zip = raw_dir / "eia8602024.zip"
    download_file(eia860_url, eia860_zip, overwrite=overwrite)
    extract_zip(eia860_zip, raw_dir / "eia_2024")

    naics_url = settings["data_sources"]["naics"]["url"]
    naics_dest = root / settings["data_sources"]["naics"]["local_path"]
    download_file(naics_url, naics_dest, overwrite=overwrite)
    logger.info("All official datasets downloaded and extracted successfully.")


if __name__ == "__main__":
    main()
