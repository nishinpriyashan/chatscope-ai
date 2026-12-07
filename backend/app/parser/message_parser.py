from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from app.parser.format_detector import FormatDetectionResult, parse_whatsapp_datetime
from app.parser.system_message_detector import classify_message_type, split_sender_and_body


@dataclass
class RawParsedMessage:
    """Intermediate parsed WhatsApp message prior to final normalization."""

    participant: Optional[str]
    timestamp: Optional[datetime]
    content: str
    message_type: str
    is_system_message: bool


def parse_messages(
    lines: List[str], format_info: FormatDetectionResult
) -> List[RawParsedMessage]:
    """Parse WhatsApp lines into messages, preserving multiline continuations."""
    if format_info.pattern is None:
        return _parse_without_timestamps(lines)

    regex = format_info.pattern.regex
    parsed: List[RawParsedMessage] = []
    current: Optional[RawParsedMessage] = None

    for line in lines:
        stripped = line.rstrip("\n")
        match = regex.match(stripped.strip())
        if match:
            if current is not None:
                current.message_type = classify_message_type(
                    current.content, current.is_system_message
                )
                parsed.append(current)

            ts = parse_whatsapp_datetime(
                match.group("date"), match.group("time"), format_info.date_order
            )
            raw_body = match.group("body")
            sender, content, is_system = split_sender_and_body(raw_body)
            current = RawParsedMessage(
                participant=sender,
                timestamp=ts,
                content=content,
                message_type="text",
                is_system_message=is_system,
            )
        else:
            if current is not None:
                if stripped.strip() or current.content:
                    current.content = f"{current.content}\n{stripped}".rstrip("\n")
            elif stripped.strip():
                # Orphan line prior to first timestamped header: treat as system/preamble note
                parsed.append(
                    RawParsedMessage(
                        participant=None,
                        timestamp=None,
                        content=stripped.strip(),
                        message_type="system",
                        is_system_message=True,
                    )
                )

    if current is not None:
        current.message_type = classify_message_type(
            current.content, current.is_system_message
        )
        parsed.append(current)

    return parsed


def _parse_without_timestamps(lines: List[str]) -> List[RawParsedMessage]:
    """Fallback parser for conversations exported or pasted without timestamps."""
    parsed: List[RawParsedMessage] = []
    for raw_line in lines:
        cleaned = raw_line.strip()
        if not cleaned:
            continue
        colon_idx = cleaned.find(": ")
        if colon_idx > 0 and colon_idx <= 60:
            sender = cleaned[:colon_idx].strip()
            body = cleaned[colon_idx + 2 :].strip()
            parsed.append(
                RawParsedMessage(
                    participant=sender,
                    timestamp=None,
                    content=body,
                    message_type=classify_message_type(body, False),
                    is_system_message=False,
                )
            )
        else:
            parsed.append(
                RawParsedMessage(
                    participant=None,
                    timestamp=None,
                    content=cleaned,
                    message_type="text",
                    is_system_message=False,
                )
            )
    return parsed
