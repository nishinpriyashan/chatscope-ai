from pathlib import Path
from typing import List, Optional, Tuple
import uuid

from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.participant import Participant
from app.models.report import Report
from app.reports import (
    ALL_PDF_SECTIONS,
    export_conversation_csv,
    export_conversation_excel,
    generate_pdf_report,
)
from app.schemas.report import ReportListResponse, ReportSummarySchema
from app.services.analysis_service import (
    _load_owned_conversation,
    get_analytics_module,
)


def _load_messages_for_export(db: Session, conversation_id: str):
    participants = (
        db.query(Participant)
        .filter(Participant.conversation_id == conversation_id)
        .all()
    )
    p_map = {p.id: p.display_name for p in participants}

    rows = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.timestamp.asc().nulls_last(), Message.id.asc())
        .all()
    )
    return [
        {
            "id": r.id,
            "participant": p_map.get(r.participant_id) if r.participant_id else None,
            "timestamp_dt": r.timestamp,
            "message": r.content,
            "message_type": r.message_type,
            "is_system_message": r.is_system_message,
            "word_count": r.word_count,
            "character_count": r.character_count,
            "category": r.category,
            "sentiment": r.sentiment,
            "emotion": r.emotion,
        }
        for r in rows
    ]


def generate_conversation_report(
    db: Session,
    user_id: str,
    conversation_id: str,
    report_type: str,
    sections: Optional[List[str]] = None,
    inactivity_minutes: int = 60,
) -> ReportSummarySchema:
    """Generate PDF, CSV, or XLSX report on disk and record metadata in DB."""
    conv = _load_owned_conversation(db, user_id, conversation_id)
    settings = get_settings()

    report_id = str(uuid.uuid4())
    ext = report_type.lower()
    base_dir = Path(settings.REPORT_STORAGE_DIR).resolve()
    user_dir = (base_dir / user_id).resolve()
    user_dir.mkdir(parents=True, exist_ok=True)
    output_path = (user_dir / f"{report_id}.{ext}").resolve()

    overview = get_analytics_module(db, user_id, conv.id, "overview", inactivity_minutes=inactivity_minutes)
    participants = get_analytics_module(db, user_id, conv.id, "participants", inactivity_minutes=inactivity_minutes)
    activity = get_analytics_module(db, user_id, conv.id, "activity", inactivity_minutes=inactivity_minutes)
    categories = get_analytics_module(db, user_id, conv.id, "categories", inactivity_minutes=inactivity_minutes)
    sentiment = get_analytics_module(db, user_id, conv.id, "sentiment", inactivity_minutes=inactivity_minutes)
    emojis = get_analytics_module(db, user_id, conv.id, "emojis", inactivity_minutes=inactivity_minutes)
    response_times = get_analytics_module(db, user_id, conv.id, "response_times", inactivity_minutes=inactivity_minutes)
    insights = get_analytics_module(db, user_id, conv.id, "insights", inactivity_minutes=inactivity_minutes)
    messages = _load_messages_for_export(db, conv.id)

    if ext == "csv":
        export_conversation_csv(output_path, messages)
    elif ext == "xlsx":
        export_conversation_excel(
            output_path=output_path,
            conversation_title=conv.title,
            overview=overview,
            participants=participants,
            categories=categories,
            sentiment=sentiment,
            response_times=response_times,
            insights=insights,
            messages=messages,
        )
    elif ext == "pdf":
        valid_sections = (
            [s for s in sections if s in ALL_PDF_SECTIONS]
            if sections is not None
            else ALL_PDF_SECTIONS
        )
        if not valid_sections:
            raise AppException(
                message="At least one valid PDF section must be selected.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INVALID_REPORT_SECTIONS",
            )
        generate_pdf_report(
            output_path=output_path,
            conversation={
                "title": conv.title,
                "original_filename": conv.original_filename,
                "detected_format": conv.detected_format,
                "encoding": conv.encoding,
            },
            overview=overview,
            participants=participants,
            activity=activity,
            sentiment=sentiment,
            emojis=emojis,
            response_times=response_times,
            insights=insights,
            sections=valid_sections,
        )
    else:
        raise AppException(
            message="Unsupported report format.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="UNSUPPORTED_REPORT_TYPE",
        )

    report_row = Report(
        id=report_id,
        conversation_id=conv.id,
        report_type=ext,
        file_path=str(output_path),
    )
    db.add(report_row)
    db.commit()
    db.refresh(report_row)

    return ReportSummarySchema.model_validate(report_row)


def list_conversation_reports(
    db: Session, user_id: str, conversation_id: str
) -> ReportListResponse:
    """List reports generated for a conversation owned by user_id."""
    conv = _load_owned_conversation(db, user_id, conversation_id)
    rows = (
        db.query(Report)
        .filter(Report.conversation_id == conv.id)
        .order_by(Report.generated_at.desc())
        .all()
    )
    return ReportListResponse(
        conversation_id=conv.id,
        items=[ReportSummarySchema.model_validate(r) for r in rows],
    )


def resolve_report_download(
    db: Session, user_id: str, report_id: str
) -> Tuple[Path, str, str]:
    """Verify report ownership and path safety, returning (file_path, media_type, filename)."""
    row = (
        db.query(Report)
        .join(Conversation, Report.conversation_id == Conversation.id)
        .filter(Report.id == report_id, Conversation.user_id == user_id)
        .first()
    )
    if row is None:
        raise AppException(
            message="Report not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="REPORT_NOT_FOUND",
        )

    settings = get_settings()
    base_dir = Path(settings.REPORT_STORAGE_DIR).resolve()
    file_path = Path(row.file_path).resolve()

    if base_dir not in file_path.parents or not file_path.exists():
        raise AppException(
            message="Report artifact is missing or inaccessible.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="REPORT_FILE_MISSING",
        )

    media_types = {
        "pdf": "application/pdf",
        "csv": "text/csv",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    media_type = media_types.get(row.report_type, "application/octet-stream")
    download_name = f"chatscope-report-{row.id[:8]}.{row.report_type}"
    return file_path, media_type, download_name
