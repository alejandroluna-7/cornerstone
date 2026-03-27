from fastapi import APIRouter
from sqlalchemy import text

from ..db import AsyncSessionLocal
from ..schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["health"])
@router.get("/healthz", response_model=HealthResponse, tags=["health"])
async def health() -> HealthResponse:
    db_status = "ok"
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    return HealthResponse(status="ok", db=db_status)
