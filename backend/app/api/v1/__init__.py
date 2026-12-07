from fastapi import APIRouter

from app.api.v1.analysis import router as analysis_router
from app.api.v1.auth import router as auth_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.health import router as health_router
from app.api.v1.reports import router as reports_router
from app.api.v1.settings import router as settings_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["System & Health"])
api_router.include_router(auth_router)
api_router.include_router(conversations_router)
api_router.include_router(analysis_router)
api_router.include_router(reports_router)
api_router.include_router(settings_router)
