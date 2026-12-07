from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.analysis import (
    AnalyticsPayloadResponse,
    ProcessAnalysisRequest,
    ProcessAnalysisResponse,
)
from app.services.analysis_service import (
    get_analytics_module,
    process_conversation_analytics,
)

router = APIRouter(prefix="/analysis", tags=["Analytics"])


@router.post("/{conversation_id}/process", response_model=ProcessAnalysisResponse)
def process_conversation(
    conversation_id: str,
    payload: Optional[ProcessAnalysisRequest] = Body(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProcessAnalysisResponse:
    """Compute and persist Phase 3 & Phase 4 analytics and NLP results for a conversation."""
    inactivity_minutes = payload.inactivity_minutes if payload else 60
    result = process_conversation_analytics(
        db=db,
        user_id=current_user.id,
        conversation_id=conversation_id,
        inactivity_minutes=inactivity_minutes,
    )
    return ProcessAnalysisResponse(**result)


def _build_filtered_response(
    db: Session,
    user_id: str,
    conversation_id: str,
    analytics_type: str,
    inactivity_minutes: int,
    participant: Optional[str],
    date_from: Optional[datetime],
    date_to: Optional[datetime],
    category: Optional[str],
    custom_stopwords: Optional[str] = None,
    use_external_ai: bool = False,
    external_ai_provider: str = "auto",
) -> AnalyticsPayloadResponse:
    stopwords_list = (
        [w.strip() for w in custom_stopwords.split(",") if w.strip()]
        if custom_stopwords
        else None
    )
    data = get_analytics_module(
        db=db,
        user_id=user_id,
        conversation_id=conversation_id,
        analytics_type=analytics_type,
        inactivity_minutes=inactivity_minutes,
        participant=participant,
        date_from=date_from,
        date_to=date_to,
        category=category,
        custom_stopwords=stopwords_list,
        use_external_ai=use_external_ai,
        external_ai_provider=external_ai_provider,
    )
    return AnalyticsPayloadResponse(
        conversation_id=conversation_id,
        analytics_type=analytics_type,
        filters_applied={
            "inactivity_minutes": inactivity_minutes,
            "participant": participant,
            "date_from": date_from.isoformat() if date_from else None,
            "date_to": date_to.isoformat() if date_to else None,
            "category": category,
            "custom_stopwords": stopwords_list,
        },
        data=data,
    )


@router.get("/{conversation_id}/overview", response_model=AnalyticsPayloadResponse)
def get_overview_analytics(
    conversation_id: str,
    inactivity_minutes: int = Query(default=60, ge=1, le=10080),
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return general conversation statistics."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "overview",
        inactivity_minutes, participant, date_from, date_to, category,
    )


@router.get("/{conversation_id}/participants", response_model=AnalyticsPayloadResponse)
def get_participants_analytics(
    conversation_id: str,
    inactivity_minutes: int = Query(default=60, ge=1, le=10080),
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return per-participant statistics and communication comparisons."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "participants",
        inactivity_minutes, participant, date_from, date_to, category,
    )


@router.get("/{conversation_id}/activity", response_model=AnalyticsPayloadResponse)
def get_activity_analytics(
    conversation_id: str,
    inactivity_minutes: int = Query(default=60, ge=1, le=10080),
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return hourly, daily, weekly, monthly, yearly, and inactivity analytics."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "activity",
        inactivity_minutes, participant, date_from, date_to, category,
    )


@router.get("/{conversation_id}/categories", response_model=AnalyticsPayloadResponse)
def get_category_analytics(
    conversation_id: str,
    inactivity_minutes: int = Query(default=60, ge=1, le=10080),
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return rule-based multi-label message category counts."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "categories",
        inactivity_minutes, participant, date_from, date_to, category,
    )


@router.get("/{conversation_id}/response-times", response_model=AnalyticsPayloadResponse)
def get_response_time_analytics(
    conversation_id: str,
    inactivity_minutes: int = Query(default=60, ge=1, le=10080),
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return reply latency metrics within the configured inactivity window."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "response_times",
        inactivity_minutes, participant, date_from, date_to, category,
    )


@router.get("/{conversation_id}/sentiment", response_model=AnalyticsPayloadResponse)
def get_sentiment_analytics(
    conversation_id: str,
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return VADER sentiment distribution, trends, and 8-emotion estimates."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "sentiment",
        60, participant, date_from, date_to, category,
    )


@router.get("/{conversation_id}/emojis", response_model=AnalyticsPayloadResponse)
def get_emoji_analytics(
    conversation_id: str,
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return top emojis and per-participant emoji usage comparison."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "emojis",
        60, participant, date_from, date_to, category,
    )


@router.get("/{conversation_id}/words", response_model=AnalyticsPayloadResponse)
def get_word_analytics(
    conversation_id: str,
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    custom_stopwords: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return stopword-filtered words, phrases, questions, and word cloud images."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "words",
        60, participant, date_from, date_to, category,
        custom_stopwords=custom_stopwords,
    )


@router.get("/{conversation_id}/insights", response_model=AnalyticsPayloadResponse)
def get_insights_analytics(
    conversation_id: str,
    participant: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    use_external_ai: bool = Query(default=False),
    provider: str = Query(default="auto"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsPayloadResponse:
    """Return TF-IDF topics, metric-grounded insights, and optional external AI summary."""
    return _build_filtered_response(
        db, current_user.id, conversation_id, "insights",
        60, participant, date_from, date_to, category,
        use_external_ai=use_external_ai,
        external_ai_provider=provider,
    )
