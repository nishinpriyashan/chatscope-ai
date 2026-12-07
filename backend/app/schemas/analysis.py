from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ProcessAnalysisRequest(BaseModel):
    """Configuration options when running or re-running conversation analytics."""

    inactivity_minutes: int = Field(default=60, ge=1, le=10080)


class ProcessAnalysisResponse(BaseModel):
    """Summary returned after processing Phase 3 analytics."""

    conversation_id: str
    status: str
    inactivity_minutes: int
    generated_types: List[str]
    generated_at: datetime


class AnalyticsPayloadResponse(BaseModel):
    """Generic wrapper for structured analytics module responses."""

    conversation_id: str
    analytics_type: str
    filters_applied: Dict[str, Any]
    data: Dict[str, Any]
