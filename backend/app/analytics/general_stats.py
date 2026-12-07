from datetime import datetime
from typing import Any, Dict, List, Optional


def _format_duration(seconds: float) -> str:
    if seconds <= 0:
        return "0 minutes"
    total_minutes = int(seconds // 60)
    days, rem_min = divmod(total_minutes, 60 * 24)
    hours, minutes = divmod(rem_min, 60)
    parts: List[str] = []
    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes or not parts:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    return ", ".join(parts)


def compute_general_stats(
    messages: List[Dict[str, Any]],
    participants_count: int,
) -> Dict[str, Any]:
    """Calculate overall conversation volume, length, date span, and rate metrics."""
    total_messages = len(messages)
    user_messages = [m for m in messages if not m.get("is_system_message")]
    system_messages = total_messages - len(user_messages)
    media_messages = sum(1 for m in user_messages if m.get("message_type") == "media")
    deleted_messages = sum(1 for m in user_messages if m.get("message_type") == "deleted")
    text_messages = [m for m in user_messages if m.get("message_type") == "text"]

    total_words = sum(int(m.get("word_count", 0)) for m in user_messages)
    total_characters = sum(int(m.get("character_count", 0)) for m in user_messages)

    text_count = len(text_messages)
    avg_message_length = round(
        sum(int(m.get("character_count", 0)) for m in text_messages) / text_count, 2
    ) if text_count else 0.0
    avg_words_per_message = round(
        sum(int(m.get("word_count", 0)) for m in text_messages) / text_count, 2
    ) if text_count else 0.0

    timestamps: List[datetime] = [
        m["timestamp_dt"] for m in messages if m.get("timestamp_dt") is not None
    ]
    first_dt: Optional[datetime] = min(timestamps) if timestamps else None
    last_dt: Optional[datetime] = max(timestamps) if timestamps else None

    if first_dt and last_dt:
        span_seconds = max(0.0, (last_dt - first_dt).total_seconds())
        active_days = max(1.0, (last_dt.date() - first_dt.date()).days + 1)
        active_months = max(
            1.0,
            ((last_dt.year - first_dt.year) * 12 + (last_dt.month - first_dt.month) + 1),
        )
        duration_days = round(span_seconds / 86400.0, 2)
        duration_human = _format_duration(span_seconds)
        messages_per_day = round(len(user_messages) / active_days, 2)
        messages_per_month = round(len(user_messages) / active_months, 2)
    else:
        duration_days = 0.0
        duration_human = "Unknown (no timestamps)"
        messages_per_day = 0.0
        messages_per_month = 0.0

    return {
        "total_messages": total_messages,
        "user_messages": len(user_messages),
        "system_messages": system_messages,
        "media_messages": media_messages,
        "deleted_messages": deleted_messages,
        "total_participants": participants_count,
        "total_words": total_words,
        "total_characters": total_characters,
        "average_message_length": avg_message_length,
        "average_words_per_message": avg_words_per_message,
        "first_message_date": first_dt.isoformat() if first_dt else None,
        "last_message_date": last_dt.isoformat() if last_dt else None,
        "duration_days": duration_days,
        "conversation_duration": duration_human,
        "messages_per_day": messages_per_day,
        "messages_per_month": messages_per_month,
    }
