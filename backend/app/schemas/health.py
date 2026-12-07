from datetime import datetime
from typing import List

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    app_name: str
    version: str
    environment: str
    database_connected: bool
    database_dialect: str
    timestamp: datetime


class PhaseStatusItem(BaseModel):
    """Roadmap phase availability metadata."""

    phase: int
    name: str
    status: str


class SystemCapabilitiesResponse(BaseModel):
    """Live system capabilities and roadmap status exposed to the frontend shell."""

    app_name: str
    version: str
    max_upload_size_mb: int
    external_ai_enabled: bool
    supported_formats: List[str]
    phases: List[PhaseStatusItem]
