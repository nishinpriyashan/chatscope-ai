from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.schemas.health import (
    HealthResponse,
    PhaseStatusItem,
    SystemCapabilitiesResponse,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """Verify API liveness and database connectivity."""
    settings = get_settings()
    db_connected = False
    dialect = "unknown"

    try:
        db.execute(text("SELECT 1"))
        db_connected = True
        dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    except Exception:
        db_connected = False

    payload = HealthResponse(
        status="ok" if db_connected else "degraded",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        database_connected=db_connected,
        database_dialect=dialect,
        timestamp=datetime.now(timezone.utc),
    )
    if not db_connected:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(mode="json"),
        )
    return payload


@router.get("/system/capabilities", response_model=SystemCapabilitiesResponse)
def system_capabilities() -> SystemCapabilitiesResponse:
    """Return active backend capabilities and development phase statuses."""
    settings = get_settings()
    return SystemCapabilitiesResponse(
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        max_upload_size_mb=settings.MAX_UPLOAD_SIZE_MB,
        external_ai_enabled=settings.ENABLE_EXTERNAL_AI,
        supported_formats=[".txt (UTF-8, UTF-16)"],
        phases=[
            PhaseStatusItem(phase=1, name="Project Foundation", status="completed"),
            PhaseStatusItem(phase=2, name="WhatsApp Parser Engine", status="completed"),
            PhaseStatusItem(phase=3, name="Analytics Engine", status="completed"),
            PhaseStatusItem(phase=4, name="NLP & AI Insights", status="completed"),
            PhaseStatusItem(phase=5, name="Interactive Dashboard", status="completed"),
            PhaseStatusItem(phase=6, name="Report Generation", status="completed"),
            PhaseStatusItem(phase=7, name="Auth & Security", status="completed"),
            PhaseStatusItem(phase=8, name="Testing & Optimization", status="completed"),
            PhaseStatusItem(phase=9, name="Deployment", status="completed"),
        ],
    )
