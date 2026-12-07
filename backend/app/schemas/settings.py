from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel, Field


class UserSettingsResponse(BaseModel):
    """Persisted user preferences."""

    default_inactivity_minutes: int
    allow_external_ai: bool
    custom_stopwords: List[str]
    preferred_date_order: str
    updated_at: datetime


class UpdateUserSettingsRequest(BaseModel):
    """Partial or full update payload for user settings."""

    default_inactivity_minutes: int = Field(default=60, ge=1, le=10080)
    allow_external_ai: bool = False
    custom_stopwords: List[str] = Field(default_factory=list, max_length=200)
    preferred_date_order: Literal["auto", "dmy", "mdy", "ymd"] = "auto"


class PurgeConversationsResponse(BaseModel):
    """Result of deleting all conversations for the current user."""

    deleted_conversations: int


class CleanupTempFilesResponse(BaseModel):
    """Result of cleaning up stale temporary upload files."""

    removed_files: int
