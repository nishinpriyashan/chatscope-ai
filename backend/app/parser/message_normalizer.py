from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from app.parser.encoding_detector import detect_and_decode
from app.parser.format_detector import FormatDetectionResult, detect_format
from app.parser.message_parser import RawParsedMessage, parse_messages
from app.parser.participant_extractor import ExtractedParticipant, extract_participants


@dataclass
class ParsedConversationResult:
    """Complete output of the Phase 2 WhatsApp TXT parsing pipeline."""

    conversation_id: str
    encoding: str
    bom_detected: bool
    format_info: FormatDetectionResult
    messages: List[Dict[str, Any]]
    participants: List[ExtractedParticipant]
    first_message_at: Optional[datetime]
    last_message_at: Optional[datetime]
    system_message_count: int
    media_message_count: int


def _count_words(text: str, message_type: str, is_system: bool) -> int:
    if is_system or message_type in {"media", "deleted", "call"}:
        return 0
    return len([tok for tok in text.split() if tok.strip()])


def normalize_messages(
    conversation_id: str, raw_messages: List[RawParsedMessage]
) -> List[Dict[str, Any]]:
    """Convert raw parsed messages into the canonical normalized message schema."""
    normalized: List[Dict[str, Any]] = []
    for item in raw_messages:
        content = item.content.strip()
        word_count = _count_words(content, item.message_type, item.is_system_message)
        normalized.append(
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conversation_id,
                "participant": item.participant,
                "timestamp": item.timestamp.isoformat() if item.timestamp else None,
                "_timestamp_dt": item.timestamp,
                "message": content,
                "message_type": item.message_type,
                "is_system_message": item.is_system_message,
                "word_count": word_count,
                "character_count": len(content),
            }
        )
    return normalized


def parse_whatsapp_bytes(
    raw_bytes: bytes,
    conversation_id: Optional[str] = None,
    preferred_date_order: str = "auto",
) -> ParsedConversationResult:
    """Run the full 6-stage WhatsApp TXT parsing pipeline on raw uploaded bytes."""
    conv_id = conversation_id or str(uuid.uuid4())
    encoding_res = detect_and_decode(raw_bytes)
    lines = encoding_res.text.split("\n")
    format_info = detect_format(lines, preferred_date_order=preferred_date_order)
    raw_messages = parse_messages(lines, format_info)
    normalized = normalize_messages(conv_id, raw_messages)
    participants = extract_participants(normalized)

    timestamps = [m["_timestamp_dt"] for m in normalized if m["_timestamp_dt"] is not None]
    first_ts = min(timestamps) if timestamps else None
    last_ts = max(timestamps) if timestamps else None

    system_count = sum(1 for m in normalized if m["is_system_message"])
    media_count = sum(1 for m in normalized if m["message_type"] == "media")

    return ParsedConversationResult(
        conversation_id=conv_id,
        encoding=encoding_res.encoding,
        bom_detected=encoding_res.bom_detected,
        format_info=format_info,
        messages=normalized,
        participants=participants,
        first_message_at=first_ts,
        last_message_at=last_ts,
        system_message_count=system_count,
        media_message_count=media_count,
    )
