from fastapi import APIRouter
from app.schemas.health import HealthResponse
from app.config import settings

router = APIRouter(prefix="/api", tags=["System"])

@router.get("/health", response_model=HealthResponse)
async def get_health():
    """Application health monitoring probe."""
    return HealthResponse(
        status="healthy",
        application="Data Analyst Copilot",
        version="1.0.0"
    )
