"""FastAPI routes — HTML dashboard."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ui.config import templates_dir
from ui.services import presentation as pres
from ui.services.dashboard import (
    DashboardEmptyError,
    DashboardNotFoundError,
    build_dashboard,
)

router = APIRouter()
templates = Jinja2Templates(directory=str(templates_dir()))
templates.env.globals["dissent_label"] = pres.dissent_label
templates.env.globals["coherence_percent"] = pres.coherence_percent
templates.env.globals["phase_tone"] = pres.phase_tone


@router.get("/", response_class=HTMLResponse)
async def dashboard_latest(request: Request) -> HTMLResponse:
    try:
        vm = build_dashboard(None)
    except DashboardEmptyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"vm": vm, "title": f"Daily Market Brief — {vm.snapshot_date}"},
    )


@router.get("/date/{snapshot_date}", response_class=HTMLResponse)
async def dashboard_date(request: Request, snapshot_date: str) -> HTMLResponse:
    try:
        vm = build_dashboard(snapshot_date)
    except DashboardNotFoundError as exc:
        return templates.TemplateResponse(
            request,
            "error.html",
            {
                "requested": exc.requested,
                "suggestion": exc.suggestion,
                "title": "Date not found",
            },
            status_code=404,
        )
    except DashboardEmptyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"vm": vm, "title": f"Daily Market Brief — {vm.snapshot_date}"},
    )


@router.get("/health")
async def health() -> dict[str, object]:
    try:
        vm = build_dashboard(None)
        return {"ok": True, "latest": vm.latest_available_date}
    except DashboardEmptyError:
        return {"ok": False, "latest": None}
