from collections import Counter, defaultdict
import re
from typing import Any, Dict, List, Optional

from app.analytics.emoji_utils import extract_emojis


_BASIC_STOPWORDS = {
    "the", "is", "and", "to", "a", "of", "in", "it", "you", "i", "that", "for",
    "on", "with", "this", "be", "are", "was", "as", "at", "by", "or", "an",
    "we", "me", "my", "so", "if", "do", "not", "but", "have", "from", "they",
    "he", "she", "his", "her", "your", "our", "just", "im", "i'm", "its", "it's",
    "can", "will", "all", "about", "there", "what", "when", "how", "who",
}

_WORD_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)


def compute_participant_stats(
    messages: List[Dict[str, Any]],
    inactivity_minutes: int = 60,
    response_summary: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute per-participant quantitative metrics and communication leaderboards."""
    user_messages = [
        m for m in messages
        if not m.get("is_system_message") and m.get("participant")
    ]
    total_user_msgs = len(user_messages)

    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for m in user_messages:
        grouped[str(m["participant"])].append(m)

    # Conversation initiations: first message or first message after inactivity >= threshold
    initiations: Counter[str] = Counter()
    prev_ts = None
    for m in user_messages:
        ts = m.get("timestamp_dt")
        sender = str(m["participant"])
        if prev_ts is None:
            initiations[sender] += 1
        elif ts is not None:
            gap_minutes = (ts - prev_ts).total_seconds() / 60.0
            if gap_minutes >= inactivity_minutes:
                initiations[sender] += 1
        if ts is not None:
            prev_ts = ts

    resp_by_participant = (response_summary or {}).get("by_participant", {})
    participant_rows: List[Dict[str, Any]] = []

    for name, p_msgs in grouped.items():
        msg_count = len(p_msgs)
        total_words = sum(int(m.get("word_count", 0)) for m in p_msgs)
        total_chars = sum(int(m.get("character_count", 0)) for m in p_msgs)
        text_msgs = [m for m in p_msgs if m.get("message_type") == "text"]

        avg_len = round(
            sum(int(m.get("character_count", 0)) for m in text_msgs) / len(text_msgs), 2
        ) if text_msgs else 0.0
        avg_words = round(
            sum(int(m.get("word_count", 0)) for m in text_msgs) / len(text_msgs), 2
        ) if text_msgs else 0.0

        day_counts: Counter[str] = Counter()
        hour_counts: Counter[int] = Counter()
        word_counts: Counter[str] = Counter()
        emoji_counts: Counter[str] = Counter()
        media_count = 0
        question_count = 0
        longest_msg_obj: Optional[Dict[str, Any]] = None

        for m in p_msgs:
            ts = m.get("timestamp_dt")
            if ts is not None:
                day_counts[ts.strftime("%Y-%m-%d")] += 1
                hour_counts[ts.hour] += 1

            mtype = m.get("message_type", "text")
            if mtype == "media":
                media_count += 1
                continue
            if mtype == "deleted":
                continue

            content = str(m.get("message", ""))
            if "?" in content:
                question_count += 1

            if longest_msg_obj is None or len(content) > int(longest_msg_obj["character_count"]):
                preview = content[:160] + ("..." if len(content) > 160 else "")
                longest_msg_obj = {
                    "character_count": len(content),
                    "word_count": int(m.get("word_count", 0)),
                    "preview": preview,
                    "timestamp": ts.isoformat() if ts else None,
                }

            for em in extract_emojis(content):
                emoji_counts[em] += 1

            for tok in _WORD_RE.findall(content.lower()):
                if len(tok) > 1 and tok not in _BASIC_STOPWORDS:
                    word_counts[tok] += 1

        most_active_day = day_counts.most_common(1)[0][0] if day_counts else None
        most_active_hour = hour_counts.most_common(1)[0][0] if hour_counts else None
        total_emojis = sum(emoji_counts.values())
        resp_metrics = resp_by_participant.get(name, {})

        participant_rows.append(
            {
                "participant": name,
                "total_messages": msg_count,
                "total_words": total_words,
                "total_characters": total_chars,
                "average_message_length": avg_len,
                "average_words_per_message": avg_words,
                "percentage_of_messages": round((msg_count / total_user_msgs) * 100.0, 2)
                if total_user_msgs
                else 0.0,
                "most_active_day": most_active_day,
                "most_active_hour": most_active_hour,
                "longest_message": longest_msg_obj,
                "top_words": [
                    {"word": w, "count": c} for w, c in word_counts.most_common(10)
                ],
                "emoji_count": total_emojis,
                "top_emojis": [
                    {"emoji": e, "count": c} for e, c in emoji_counts.most_common(8)
                ],
                "media_count": media_count,
                "question_count": question_count,
                "conversations_started": initiations.get(name, 0),
                "average_response_seconds": resp_metrics.get("average_response_seconds"),
                "response_rate_percent": resp_metrics.get("response_rate_percent", 0.0),
            }
        )

    participant_rows.sort(key=lambda r: r["total_messages"], reverse=True)

    def _top_by(key: str) -> Optional[str]:
        if not participant_rows:
            return None
        best = max(participant_rows, key=lambda r: r.get(key) or 0)
        return best["participant"] if (best.get(key) or 0) > 0 else None

    communication_summary = {
        "most_messages": _top_by("total_messages"),
        "longest_average_messages": _top_by("average_message_length"),
        "most_conversation_initiations": _top_by("conversations_started"),
        "most_questions": _top_by("question_count"),
        "most_emojis": _top_by("emoji_count"),
        "highest_response_rate": _top_by("response_rate_percent"),
        "methodology": (
            f"Conversation initiation counts the first message of the chat plus any message "
            f"following an inactivity gap of at least {inactivity_minutes} minutes. "
            f"Response rate measures the share of cross-participant turns replied to within "
            f"{inactivity_minutes} minutes. Metrics describe observable messaging counts only."
        ),
    }

    return {
        "participants": participant_rows,
        "communication_summary": communication_summary,
    }
