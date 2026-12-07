from pathlib import Path
from typing import Dict, List, Optional, Tuple
import uuid

from fastapi import status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.participant import Participant
from app.parser.message_normalizer import ParsedConversationResult, parse_whatsapp_bytes
from app.schemas.conversation import (
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationSummarySchema,
    ConversationUploadResponse,
    NormalizedMessageSchema,
    ParticipantSummarySchema,
    ParserReportSchema,
)


ALLOWED_DATE_ORDERS = {"auto", "dmy", "mdy", "ymd"}
PREVIEW_LIMIT = 20


def validate_upload_metadata(filename: Optional[str], raw_bytes: bytes) -> str:
    """Validate uploaded filename extension and size constraints."""
    settings = get_settings()
    clean_name = Path(filename or "").name.strip()
    if not clean_name:
        raise AppException(
            message="Missing filename on uploaded file.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_FILENAME",
        )
    if not clean_name.lower().endswith(".txt"):
        raise AppException(
            message="Only exported WhatsApp .txt files are supported.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="UNSUPPORTED_FILE_TYPE",
        )
    if len(raw_bytes) == 0:
        raise AppException(
            message="Uploaded file is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="EMPTY_FILE",
        )
    if len(raw_bytes) > settings.max_upload_size_bytes:
        raise AppException(
            message=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            error_code="FILE_TOO_LARGE",
        )
    return clean_name


def _write_and_cleanup_temp_file(raw_bytes: bytes) -> Path:
    """Temporarily stage uploaded bytes under an isolated UUID path for safe inspection."""
    settings = get_settings()
    upload_dir = Path(settings.UPLOAD_STORAGE_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    temp_path = upload_dir / f"{uuid.uuid4()}.txt"
    temp_path.write_bytes(raw_bytes)
    return temp_path


def _build_parser_report(parsed: ParsedConversationResult) -> ParserReportSchema:
    fmt = parsed.format_info
    return ParserReportSchema(
        encoding=parsed.encoding,
        bom_detected=parsed.bom_detected,
        detected_format=fmt.format_name,
        date_order=fmt.date_order,
        date_order_ambiguous=fmt.date_order_ambiguous,
        uses_12h_clock=fmt.uses_12h_clock,
        confidence=fmt.confidence,
        requires_confirmation=fmt.requires_confirmation,
        matched_header_lines=fmt.matched_header_lines,
        total_non_empty_lines=fmt.total_non_empty_lines,
        system_message_count=parsed.system_message_count,
        media_message_count=parsed.media_message_count,
        warnings=fmt.warnings,
    )


def _to_preview_messages(parsed: ParsedConversationResult) -> List[NormalizedMessageSchema]:
    return [
        NormalizedMessageSchema(
            id=msg["id"],
            conversation_id=msg["conversation_id"],
            participant=msg["participant"],
            timestamp=msg["timestamp"],
            message=msg["message"],
            message_type=msg["message_type"],
            is_system_message=msg["is_system_message"],
            word_count=msg["word_count"],
            character_count=msg["character_count"],
        )
        for msg in parsed.messages[:PREVIEW_LIMIT]
    ]


def _derive_title(clean_filename: str, custom_title: Optional[str]) -> str:
    if custom_title and custom_title.strip():
        return custom_title.strip()[:255]
    stem = Path(clean_filename).stem
    return stem.replace("_", " ").replace("-", " ").strip()[:255] or "WhatsApp Conversation"


def process_uploaded_conversation(
    db: Session,
    user_id: str,
    filename: Optional[str],
    raw_bytes: bytes,
    title: Optional[str] = None,
    date_order: str = "auto",
    confirm_low_confidence: bool = False,
    preview_only: bool = False,
) -> Tuple[ConversationUploadResponse, int]:
    """Validate, safely stage, parse, and optionally persist an uploaded WhatsApp chat."""
    clean_name = validate_upload_metadata(filename, raw_bytes)
    normalized_date_order = (date_order or "auto").lower()
    if normalized_date_order not in ALLOWED_DATE_ORDERS:
        raise AppException(
            message="date_order must be one of: auto, dmy, mdy, ymd.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_DATE_ORDER",
        )

    temp_path = _write_and_cleanup_temp_file(raw_bytes)
    try:
        staged_bytes = temp_path.read_bytes()
        try:
            parsed = parse_whatsapp_bytes(
                staged_bytes,
                preferred_date_order=normalized_date_order,
            )
        except ValueError as exc:
            raise AppException(
                message=str(exc),
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INVALID_TEXT_ENCODING",
            ) from exc
    finally:
        # Automatic temporary file cleanup to avoid storing redundant private copies
        temp_path.unlink(missing_ok=True)

    report = _build_parser_report(parsed)
    participants_preview = [
        ParticipantSummarySchema(
            display_name=p.display_name,
            total_messages=p.total_messages,
            total_words=p.total_words,
        )
        for p in parsed.participants
    ]
    preview_messages = _to_preview_messages(parsed)

    if preview_only:
        return (
            ConversationUploadResponse(
                status="preview",
                conversation=None,
                parser_report=report,
                participants_preview=participants_preview,
                preview_messages=preview_messages,
            ),
            status.HTTP_200_OK,
        )

    if report.requires_confirmation and not confirm_low_confidence:
        return (
            ConversationUploadResponse(
                status="confirmation_required",
                conversation=None,
                parser_report=report,
                participants_preview=participants_preview,
                preview_messages=preview_messages,
            ),
            status.HTTP_200_OK,
        )

    conversation = Conversation(
        id=parsed.conversation_id,
        user_id=user_id,
        title=_derive_title(clean_name, title),
        original_filename=clean_name,
        encoding=parsed.encoding,
        detected_format=parsed.format_info.format_name,
        parser_confidence=parsed.format_info.confidence,
        first_message_at=parsed.first_message_at,
        last_message_at=parsed.last_message_at,
        total_messages=len(parsed.messages),
        processing_status="parsed",
    )
    db.add(conversation)
    db.flush()

    participant_id_map: Dict[str, str] = {}
    for p in parsed.participants:
        participant_row = Participant(
            conversation_id=conversation.id,
            display_name=p.display_name,
            total_messages=p.total_messages,
            total_words=p.total_words,
        )
        db.add(participant_row)
        db.flush()
        participant_id_map[p.display_name] = participant_row.id

    message_dicts = [
        {
            "id": msg["id"],
            "conversation_id": conversation.id,
            "participant_id": participant_id_map.get(msg["participant"])
            if msg["participant"]
            else None,
            "timestamp": msg["_timestamp_dt"],
            "content": msg["message"],
            "message_type": msg["message_type"],
            "is_system_message": msg["is_system_message"],
            "word_count": msg["word_count"],
            "character_count": msg["character_count"],
        }
        for msg in parsed.messages
    ]
    batch_size = 5000
    for start in range(0, len(message_dicts), batch_size):
        db.execute(Message.__table__.insert(), message_dicts[start : start + batch_size])
    db.commit()
    db.refresh(conversation)

    summary = ConversationSummarySchema(
        id=conversation.id,
        title=conversation.title,
        original_filename=conversation.original_filename,
        encoding=conversation.encoding,
        detected_format=conversation.detected_format,
        parser_confidence=conversation.parser_confidence,
        uploaded_at=conversation.uploaded_at,
        first_message_at=conversation.first_message_at,
        last_message_at=conversation.last_message_at,
        total_messages=conversation.total_messages,
        participant_count=len(parsed.participants),
        processing_status=conversation.processing_status,
    )

    return (
        ConversationUploadResponse(
            status="saved",
            conversation=summary,
            parser_report=report,
            participants_preview=participants_preview,
            preview_messages=preview_messages,
        ),
        status.HTTP_201_CREATED,
    )


def list_user_conversations(
    db: Session,
    user_id: str,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
) -> ConversationListResponse:
    """List conversations belonging strictly to the current user."""
    query = db.query(Conversation).filter(Conversation.user_id == user_id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            Conversation.title.ilike(term) | Conversation.original_filename.ilike(term)
        )

    total = query.count()
    items_orm = (
        query.order_by(Conversation.uploaded_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    conv_ids = [c.id for c in items_orm]
    participant_counts: Dict[str, int] = {}
    if conv_ids:
        counts = (
            db.query(Participant.conversation_id, func.count(Participant.id))
            .filter(Participant.conversation_id.in_(conv_ids))
            .group_by(Participant.conversation_id)
            .all()
        )
        participant_counts = {cid: cnt for cid, cnt in counts}

    items = [
        ConversationSummarySchema(
            id=c.id,
            title=c.title,
            original_filename=c.original_filename,
            encoding=c.encoding,
            detected_format=c.detected_format,
            parser_confidence=c.parser_confidence,
            uploaded_at=c.uploaded_at,
            first_message_at=c.first_message_at,
            last_message_at=c.last_message_at,
            total_messages=c.total_messages,
            participant_count=participant_counts.get(c.id, 0),
            processing_status=c.processing_status,
        )
        for c in items_orm
    ]

    return ConversationListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


def get_user_conversation_detail(
    db: Session,
    user_id: str,
    conversation_id: str,
    page: int = 1,
    page_size: int = 50,
) -> ConversationDetailResponse:
    """Return a single conversation and paginated normalized messages owned by user_id."""
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
        .first()
    )
    if conv is None:
        raise AppException(
            message="Conversation not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="CONVERSATION_NOT_FOUND",
        )

    participants_orm = (
        db.query(Participant)
        .filter(Participant.conversation_id == conv.id)
        .order_by(Participant.total_messages.desc())
        .all()
    )
    participant_name_map = {p.id: p.display_name for p in participants_orm}

    msg_query = db.query(Message).filter(Message.conversation_id == conv.id)
    total_messages = msg_query.count()
    messages_orm = (
        msg_query.order_by(Message.timestamp.asc().nulls_last(), Message.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    messages = [
        NormalizedMessageSchema(
            id=m.id,
            conversation_id=m.conversation_id,
            participant=participant_name_map.get(m.participant_id)
            if m.participant_id
            else None,
            timestamp=m.timestamp.isoformat() if m.timestamp else None,
            message=m.content,
            message_type=m.message_type,
            is_system_message=m.is_system_message,
            word_count=m.word_count,
            character_count=m.character_count,
        )
        for m in messages_orm
    ]

    summary = ConversationSummarySchema(
        id=conv.id,
        title=conv.title,
        original_filename=conv.original_filename,
        encoding=conv.encoding,
        detected_format=conv.detected_format,
        parser_confidence=conv.parser_confidence,
        uploaded_at=conv.uploaded_at,
        first_message_at=conv.first_message_at,
        last_message_at=conv.last_message_at,
        total_messages=conv.total_messages,
        participant_count=len(participants_orm),
        processing_status=conv.processing_status,
    )

    return ConversationDetailResponse(
        conversation=summary,
        participants=[ParticipantSummarySchema.model_validate(p) for p in participants_orm],
        messages=messages,
        total_messages=total_messages,
        page=page,
        page_size=page_size,
    )


def delete_user_conversation(db: Session, user_id: str, conversation_id: str) -> None:
    """Permanently delete a conversation, cascaded DB rows, and any generated report files."""
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
        .first()
    )
    if conv is None:
        raise AppException(
            message="Conversation not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="CONVERSATION_NOT_FOUND",
        )
    for rep in list(conv.reports):
        try:
            Path(rep.file_path).unlink(missing_ok=True)
        except OSError:
            pass
    db.delete(conv)
    db.commit()
