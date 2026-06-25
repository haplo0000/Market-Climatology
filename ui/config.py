"""UI configuration — read-only database path."""

from __future__ import annotations

import os
from pathlib import Path

from umsm.paths import PROJECT_ROOT


def sqlite_path() -> Path:
    override = os.environ.get("UMSM_DB_PATH")
    if override:
        return Path(override)
    return PROJECT_ROOT / "data" / "umsm.sqlite"


def templates_dir() -> Path:
    return Path(__file__).resolve().parent / "templates"


def static_dir() -> Path:
    return Path(__file__).resolve().parent / "static"
