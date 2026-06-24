"""Shared path helpers."""

from __future__ import annotations

from pathlib import Path

MVE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = MVE_ROOT.parent


def resolve_project_path(path_str: str) -> Path:
    path = Path(path_str)
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()
