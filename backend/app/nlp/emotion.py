from collections import Counter, defaultdict
import re
from typing import Any, Dict, List, Optional, Tuple


EMOTION_PATTERNS: Tuple[Tuple[str, List[re.Pattern[str]]], ...] = (
    (
        "Gratitude",
        [
            re.compile(
                r"\b(thank|thanks|thank you|thx|ty|grateful|appreciate|appreciated|sthuthi|cheers)\b",
                re.IGNORECASE,
            ),
            re.compile(r"🙏"),
        ],
    ),
    (
        "Excitement",
        [
            re.compile(
                r"\b(excited|exciting|awesome|amazing|woohoo|cant wait|can't wait|thrilled|hyped|lets go|let's go)\b",
                re.IGNORECASE,
            ),
            re.compile(r"[🎉🥳🚀🔥🙌]"),
        ],
    ),
    (
        "Happiness",
        [
            re.compile(
                r"\b(happy|glad|joy|wonderful|lovely|great|good|nice|enjoyed|pleased|ela|supiri)\b",
                re.IGNORECASE,
            ),
            re.compile(r"[😊😄😁😃❤️💛]"),
        ],
    ),
    (
        "Sadness",
        [
            re.compile(
                r"\b(sad|sorry|miss you|missed|heartbroken|unfortunate|disappointed|depressed|lonely|cry)\b",
                re.IGNORECASE,
            ),
            re.compile(r"[😢😭😞😔💔]"),
        ],
    ),
    (
        "Anger",
        [
            re.compile(
                r"\b(angry|furious|mad|hate|outraged|unacceptable|ridiculous|fed up)\b",
                re.IGNORECASE,
            ),
            re.compile(r"[😡🤬😠]"),
        ],
    ),
    (
        "Fear",
        [
            re.compile(
                r"\b(afraid|scared|worried|anxious|nervous|terrified|panic|fear|concerned)\b",
                re.IGNORECASE,
            ),
            re.compile(r"[😨😰😱]"),
        ],
    ),
    (
        "Surprise",
        [
            re.compile(
                r"\b(wow|whoa|omg|unbelievable|shocked|surprised|really\?!|no way)\b",
                re.IGNORECASE,
            ),
            re.compile(r"[😮😲🤯]"),
        ],
    ),
    (
        "Frustration",
        [
            re.compile(
                r"\b(frustrated|frustrating|annoyed|annoying|stuck|broken|again\?!|ugh|tired of|still waiting)\b",
                re.IGNORECASE,
            ),
            re.compile(r"[😤🙄😒😩]"),
        ],
    ),
)


def classify_message_emotion(text: str) -> Optional[str]:
    """
    Estimate the dominant emotion category for a text message from lexical & punctuation cues.

    Returns None when no explicit emotion cues are detected so neutral logistics are not forced
    into an emotional category.
    """
    if not text or not text.strip():
        return None

    scores: Dict[str, int] = {}
    for emotion_name, patterns in EMOTION_PATTERNS:
        hits = sum(len(pat.findall(text)) for pat in patterns)
        if hits > 0:
            scores[emotion_name] = hits

    if not scores:
        return None

    return max(scores.items(), key=lambda item: item[1])[0]


def compute_emotion_analysis(messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate estimated emotion counts across all 8 required emotion categories."""
    all_emotions = [name for name, _ in EMOTION_PATTERNS]
    overall_counts: Counter[str] = Counter({name: 0 for name in all_emotions})
    by_participant: Dict[str, Counter[str]] = defaultdict(Counter)
    per_message_emotion: Dict[str, Optional[str]] = {}
    total_text = 0
    total_with_emotion = 0

    for m in messages:
        if m.get("is_system_message") or m.get("message_type") != "text":
            continue
        content = str(m.get("message", "")).strip()
        if not content:
            continue

        total_text += 1
        emotion = classify_message_emotion(content)
        per_message_emotion[str(m["id"])] = emotion
        if emotion:
            total_with_emotion += 1
            overall_counts[emotion] += 1
            if m.get("participant"):
                by_participant[str(m["participant"])][emotion] += 1

    distribution = [
        {
            "emotion": name,
            "count": overall_counts[name],
            "percentage_of_text_messages": round((overall_counts[name] / total_text) * 100.0, 2)
            if total_text
            else 0.0,
        }
        for name in all_emotions
    ]
    distribution.sort(key=lambda r: r["count"], reverse=True)

    participant_breakdown = {
        participant: [
            {"emotion": name, "count": cnt}
            for name, cnt in counts.most_common()
        ]
        for participant, counts in by_participant.items()
    }

    return {
        "total_text_messages": total_text,
        "messages_with_detected_emotion": total_with_emotion,
        "distribution": distribution,
        "by_participant": participant_breakdown,
        "per_message_emotion": per_message_emotion,
    }
