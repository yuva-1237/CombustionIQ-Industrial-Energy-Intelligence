"""Configuration loader and path resolution for CombustionIQ."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


def get_project_root() -> Path:
    """Return the repository root directory regardless of current working directory."""
    return Path(__file__).resolve().parent.parent


def load_settings(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load YAML configuration and environment variables."""
    root = get_project_root()
    env_file = root / ".env"
    if env_file.exists():
        load_dotenv(env_file)

    if config_path is None:
        env_cfg = os.getenv("COMBUSTIONIQ_CONFIG", "config/settings.yaml")
        cfg_file = Path(env_cfg)
        if not cfg_file.is_absolute():
            cfg_file = root / cfg_file
    else:
        cfg_file = Path(config_path)
        if not cfg_file.is_absolute():
            cfg_file = root / cfg_file

    with cfg_file.open("r", encoding="utf-8") as f:
        settings: dict[str, Any] = yaml.safe_load(f)

    # Resolve configured paths relative to project root
    resolved_paths: dict[str, Path] = {}
    for key, rel_path in settings.get("paths", {}).items():
        p = Path(rel_path)
        resolved_paths[key] = p if p.is_absolute() else (root / p)
    settings["resolved_paths"] = resolved_paths
    settings["project_root"] = root
    return settings
