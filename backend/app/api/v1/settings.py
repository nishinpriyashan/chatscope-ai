from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.conversation import Conversation
from app.models.settings import UserSettings
from app.models.user import User
from app.schemas.settings import (
    CleanupTempFilesResponse,
    PurgeConversationsResponse,
    UpdateUserSettingsRequest,
    UserSettingsResponse,
)

router = APIRouter(tags=["Settings & Privacy"])


def _get_or_create_settings(db: Session, user_id: str) -> UserSettings:
    row = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
    if row is None:
        row = UserSettings(user_id=user_id)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


@router.get("/settings", response_model=UserSettingsResponse)
def get_user_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserSettingsResponse:
    """Retrieve analytics and privacy preferences for the current user."""
    row = _get_or_create_settings(db, current_user.id)
    return UserSettingsResponse(
        default_inactivity_minutes=row.default_inactivity_minutes,
        allow_external_ai=row.allow_external_ai,
        custom_stopwords=row.custom_stopwords_json or [],
        preferred_date_order=row.preferred_date_order,
        updated_at=row.updated_at,
    )


@router.put("/settings", response_model=UserSettingsResponse)
def update_user_settings(
    payload: UpdateUserSettingsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserSettingsResponse:
    """Update analytics and privacy preferences for the current user."""
    row = _get_or_create_settings(db, current_user.id)
    cleaned_stopwords = sorted(
        {w.strip().lower() for w in payload.custom_stopwords if w.strip()}
    )

    row.default_inactivity_minutes = payload.default_inactivity_minutes
    row.allow_external_ai = payload.allow_external_ai
    row.custom_stopwords_json = cleaned_stopwords
    row.preferred_date_order = payload.preferred_date_order
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)

    return UserSettingsResponse(
        default_inactivity_minutes=row.default_inactivity_minutes,
        allow_external_ai=row.allow_external_ai,
        custom_stopwords=row.custom_stopwords_json or [],
        preferred_date_order=row.preferred_date_order,
        updated_at=row.updated_at,
    )


@router.post("/privacy/purge-conversations", response_model=PurgeConversationsResponse)
def purge_user_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PurgeConversationsResponse:
    """Permanently delete all conversations and generated report artifacts owned by the user."""
    convs = db.query(Conversation).filter(Conversation.user_id == current_user.id).all()
    count = len(convs)
    for conv in convs:
        for rep in list(conv.reports):
            try:
                Path(rep.file_path).unlink(missing_ok=True)
            except OSError:
                pass
        db.delete(conv)
    db.commit()
    return PurgeConversationsResponse(deleted_conversations=count)


@router.post("/privacy/cleanup-temp-files", response_model=CleanupTempFilesResponse)
def cleanup_stale_temp_files(
    _current_user: User = Depends(get_current_user),
) -> CleanupTempFilesResponse:
    """Remove temporary uploaded files older than TEMP_FILE_TTL_HOURS."""
    settings = get_settings()
    upload_dir = Path(settings.UPLOAD_STORAGE_DIR)
    if not upload_dir.exists():
        return CleanupTempFilesResponse(removed_files=0)

    cutoff = datetime.now(timezone.utc) - timedelta(hours=settings.TEMP_FILE_TTL_HOURS)
    removed = 0
    for item in upload_dir.glob("*.txt"):
        try:
            mtime = datetime.fromtimestamp(item.stat().st_mtime, tz=timezone.utc)
            if mtime <= cutoff:
                item.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    return CleanupTempFilesResponse(removed_files=removed)
