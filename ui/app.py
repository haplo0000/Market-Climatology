"""UMSM v1.0 deployable web UI — FastAPI entrypoint."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from ui.config import static_dir
from ui.routes import api, dashboard

app = FastAPI(
    title="UMSM Market-State Dashboard",
    description="Market-state intelligence only. Not a forecast. Not trading advice.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(static_dir())), name="static")
app.include_router(dashboard.router)
app.include_router(api.router)
