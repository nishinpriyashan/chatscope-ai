from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.database.base import Base
from app.database.session import engine
from app import models  # noqa: F401  Ensure ORM models are registered on metadata


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize local storage directories on startup."""
    settings = get_settings()
    Path(settings.UPLOAD_STORAGE_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.REPORT_STORAGE_DIR).mkdir(parents=True, exist_ok=True)
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    yield


def create_application() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Intelligent WhatsApp Chat Analyzer API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)

    register_exception_handlers(app)

    # Mount versioned API and standard /api prefix
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    app.include_router(api_router, prefix="/api")

    return app


app = create_application()
