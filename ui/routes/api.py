"""JSON API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ui.services.dashboard import (
    DashboardEmptyError,
    DashboardNotFoundError,
    build_dashboard,
)

router = APIRouter(prefix="/api/v1")


@router.get("/dashboard/{snapshot_date}")
async def dashboard_json(snapshot_date: str) -> dict:
    try:
        date_arg = None if snapshot_date == "latest" else snapshot_date
        vm = build_dashboard(date_arg)
        return vm.to_dict()
    except DashboardNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": str(exc),
                "requested": exc.requested,
                "suggestion": exc.suggestion,
            },
        ) from exc
    except DashboardEmptyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
