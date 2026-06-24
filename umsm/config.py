"""Load UMSM YAML configuration."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from umsm.paths import PROJECT_ROOT, resolve_project_path


def _load_yaml(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in {path}")
    return data


@lru_cache(maxsize=1)
def load_umsm_config() -> dict[str, Any]:
    return _load_yaml(PROJECT_ROOT / "config" / "umsm.yaml")


@lru_cache(maxsize=1)
def load_layers_config() -> dict[str, Any]:
    return _load_yaml(PROJECT_ROOT / "config" / "layers.yaml")


@lru_cache(maxsize=1)
def load_series_catalog() -> dict[str, Any]:
    return _load_yaml(PROJECT_ROOT / "config" / "series_catalog.yaml")


def db_path() -> Path:
    cfg = load_umsm_config()
    return resolve_project_path(cfg["paths"]["sqlite_db"])


def config_dir() -> Path:
    cfg = load_umsm_config()
    return resolve_project_path(cfg["paths"]["config_dir"])
