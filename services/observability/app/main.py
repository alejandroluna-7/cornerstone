from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .config import settings
from .routers import health, ingest, query

app = FastAPI(
    title=settings.app_title,
    version=settings.app_version,
    description="Central telemetry service for DeAcero Agentic CI infrastructure.",
)

app.include_router(health.router)
app.include_router(ingest.router)
app.include_router(query.router)

# Serve the plain HTML dashboard at /
app.mount("/", StaticFiles(directory="dashboard/static", html=True), name="dashboard")
