from collections import Counter, defaultdict
import re
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_CATEGORY_RULES: List[Tuple[str, List[str]]] = [
    (
        "Questions",
        [
            r"\?",
            r"\b(who|what|when|where|why|how|which|could you|can you|would you|did you|do you|are you|is it|kohomada|mokada|kawadda)\b",
        ],
    ),
    (
        "Greetings",
        [
            r"\b(hi|hello|hey|good morning|good afternoon|good evening|morning|heyy|hola|kohomada|subha|ayubowan)\b",
        ],
    ),
    (
        "Greetings and goodbyes",
        [
            r"\b(hi|hello|hey|good morning|good evening|good night|bye|goodbye|see you|take care|gn|gm|tata|subha rathriyak)\b",
        ],
    ),
    (
        "Emotional expressions",
        [
            r"\b(love|miss|happy|sad|angry|worried|excited|nervous|proud|grateful|cry|heart|feel)\b",
            r"[❤️😢😭😊😍😡😱🙏🎉🥳💔]",
        ],
    ),
    (
        "Positive messages",
        [
            r"\b(great|awesome|amazing|good|nice|excellent|solid|super|happy|love|perfect|congrats|well done|ela|supiri)\b",
            r"[👍😊🎉🚀😄❤️🙌]",
        ],
    ),
    (
        "Negative messages",
        [
            r"\b(bad|terrible|awful|hate|sad|angry|annoyed|problem|issue|fail|failed|broken|wrong|worst|stuck|delay)\b",
            r"[😞😢😡💔👎]",
        ],
    ),
    (
        "Apologies",
        [
            r"\b(sorry|apologize|apologies|my bad|forgive|excuse me|pardon|no worries)\b",
        ],
    ),
    (
        "Appreciation",
        [
            r"\b(thank|thanks|thank you|thx|ty|appreciate|grateful|cheers|kudos|sthuthi)\b",
            r"🙏",
        ],
    ),
    (
        "Requests",
        [
            r"\b(please|pls|plz|could you|can you|kindly|need you to|help me|send me|share|let me know)\b",
        ],
    ),
    (
        "Plans and arrangements",
        [
            r"\b(meet|meeting|call|schedule|tomorrow|tonight|today|friday|monday|weekend|at \d{1,2}(:\d{2})?|pm|am|join|location|venue|plan)\b",
        ],
    ),
    (
        "Humor",
        [
            r"\b(haha|hahaha|lol|lmao|rofl|funny|joke|kidding|hilarious)\b",
            r"[😂🤣😆😹]",
        ],
    ),
    (
        "Information sharing",
        [
            r"https?://",
            r"\b(attached|uploaded|pushed|shared|updated|document|link|report|schema|draft|file|notes|fyi)\b",
        ],
    ),
]


class RuleBasedCategoryClassifier:
    """Transparent configurable multi-label rule classifier for WhatsApp messages."""

    def __init__(self, custom_rules: Optional[List[Tuple[str, List[str]]]] = None) -> None:
        raw_rules = custom_rules if custom_rules is not None else DEFAULT_CATEGORY_RULES
        self.compiled_rules: List[Tuple[str, List[re.Pattern[str]]]] = [
            (name, [re.compile(pat, re.IGNORECASE) for pat in patterns])
            for name, patterns in raw_rules
        ]

    def classify_message(self, content: str, message_type: str, is_system: bool) -> List[str]:
        """Return all matching categories for a single message."""
        if is_system or message_type in {"media", "deleted", "call"}:
            return []

        matched: List[str] = []
        for category_name, regex_list in self.compiled_rules:
            if any(rx.search(content) for rx in regex_list):
                matched.append(category_name)

        if not matched:
            # Neutral fallback vs Other: short declarative remarks get Neutral + Other or Other
            matched.append("Neutral messages")
            matched.append("Other")
        elif "Positive messages" not in matched and "Negative messages" not in matched:
            matched.append("Neutral messages")

        return matched


def compute_category_analytics(
    messages: List[Dict[str, Any]],
    custom_rules: Optional[List[Tuple[str, List[str]]]] = None,
) -> Dict[str, Any]:
    """Classify all user text messages across configurable categories and summarize counts."""
    classifier = RuleBasedCategoryClassifier(custom_rules)
    category_counts: Counter[str] = Counter()
    by_participant: Dict[str, Counter[str]] = defaultdict(Counter)
    total_text_messages = 0
    per_message_labels: Dict[str, str] = {}

    for m in messages:
        is_sys = bool(m.get("is_system_message"))
        mtype = str(m.get("message_type", "text"))
        if is_sys or mtype != "text":
            continue

        total_text_messages += 1
        labels = classifier.classify_message(str(m.get("message", "")), mtype, is_sys)
        per_message_labels[str(m["id"])] = ", ".join(labels)

        sender = m.get("participant")
        for label in labels:
            category_counts[label] += 1
            if sender:
                by_participant[str(sender)][label] += 1

    categories_list = [
        {
            "category": cat,
            "count": count,
            "percentage_of_text_messages": round((count / total_text_messages) * 100.0, 2)
            if total_text_messages
            else 0.0,
        }
        for cat, count in category_counts.most_common()
    ]

    participant_breakdown = {
        participant: [
            {"category": cat, "count": cnt}
            for cat, cnt in counts.most_common()
        ]
        for participant, counts in by_participant.items()
    }

    return {
        "total_classified_messages": total_text_messages,
        "categories": categories_list,
        "by_participant": participant_breakdown,
        "per_message_labels": per_message_labels,
        "methodology": (
            "Transparent multi-label rule-based keyword and punctuation matching. "
            "A single message may belong to multiple categories simultaneously."
        ),
    }
