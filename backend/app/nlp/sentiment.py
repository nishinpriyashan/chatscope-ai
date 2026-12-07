from collections import Counter, defaultdict
import importlib.util
import re
from typing import Any, Dict, List, Optional

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


_SINHALA_SCRIPT_RE = re.compile(r"[\u0D80-\u0DFF]")
_TAMIL_SCRIPT_RE = re.compile(r"[\u0B80-\u0BFF]")
_SINGLISH_MARKERS_RE = re.compile(
    r"\b(machan|kohomada|mokada|eka|nadda|ow|naha|ela|supiri|hari|sthuthi|subha|kawadda|heta|aiyo)\b",
    re.IGNORECASE,
)

# Shared singleton analyzer
_VADER_ANALYZER: Optional[SentimentIntensityAnalyzer] = None


def _get_vader() -> SentimentIntensityAnalyzer:
    global _VADER_ANALYZER
    if _VADER_ANALYZER is None:
        _VADER_ANALYZER = SentimentIntensityAnalyzer()
    return _VADER_ANALYZER


def is_multilingual_transformer_available() -> bool:
    """Check whether optional Hugging Face transformers + torch are installed."""
    return (
        importlib.util.find_spec("transformers") is not None
        and importlib.util.find_spec("torch") is not None
    )


def score_message_sentiment(text: str) -> Dict[str, Any]:
    """
    Score a single message with VADER sentiment.

    VADER outputs compound in [-1.0, 1.0]; >= 0.05 is Positive, <= -0.05 is Negative, else Neutral.
    Note: VADER is calibrated for English text and does not reliably detect sarcasm or
    Sinhala/Singlish/Tamil idioms.
    """
    analyzer = _get_vader()
    scores = analyzer.polarity_scores(text)
    compound = float(scores.get("compound", 0.0))

    if compound >= 0.05:
        label = "Positive"
    elif compound <= -0.05:
        label = "Negative"
    else:
        label = "Neutral"

    return {
        "sentiment": label,
        "compound": round(compound, 4),
        "pos": round(float(scores.get("pos", 0.0)), 4),
        "neu": round(float(scores.get("neu", 0.0)), 4),
        "neg": round(float(scores.get("neg", 0.0)), 4),
    }


def compute_sentiment_analysis(
    messages: List[Dict[str, Any]],
    emotion_summary: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute overall, per-participant, and time-series sentiment metrics."""
    overall_counts: Counter[str] = Counter({"Positive": 0, "Negative": 0, "Neutral": 0})
    participant_counts: Dict[str, Counter[str]] = defaultdict(
        lambda: Counter({"Positive": 0, "Negative": 0, "Neutral": 0})
    )
    participant_compounds: Dict[str, List[float]] = defaultdict(list)
    daily_counts: Dict[str, Counter[str]] = defaultdict(
        lambda: Counter({"Positive": 0, "Negative": 0, "Neutral": 0})
    )
    daily_compounds: Dict[str, List[float]] = defaultdict(list)
    per_message_sentiment: Dict[str, str] = {}

    sinhala_count = 0
    tamil_count = 0
    singlish_count = 0
    analyzed_count = 0

    for m in messages:
        if m.get("is_system_message") or m.get("message_type") != "text":
            continue
        content = str(m.get("message", "")).strip()
        if not content:
            continue

        analyzed_count += 1
        if _SINHALA_SCRIPT_RE.search(content):
            sinhala_count += 1
        if _TAMIL_SCRIPT_RE.search(content):
            tamil_count += 1
        if _SINGLISH_MARKERS_RE.search(content):
            singlish_count += 1

        scored = score_message_sentiment(content)
        label = scored["sentiment"]
        compound = scored["compound"]

        per_message_sentiment[str(m["id"])] = label
        overall_counts[label] += 1

        sender = m.get("participant")
        if sender:
            participant_counts[str(sender)][label] += 1
            participant_compounds[str(sender)].append(compound)

        ts = m.get("timestamp_dt")
        if ts is not None:
            day_key = ts.strftime("%Y-%m-%d")
            daily_counts[day_key][label] += 1
            daily_compounds[day_key].append(compound)

    distribution = [
        {
            "sentiment": cls,
            "count": overall_counts[cls],
            "percentage": round((overall_counts[cls] / analyzed_count) * 100.0, 2)
            if analyzed_count
            else 0.0,
        }
        for cls in ("Positive", "Neutral", "Negative")
    ]

    by_participant = []
    for participant, counts in sorted(
        participant_counts.items(),
        key=lambda item: sum(item[1].values()),
        reverse=True,
    ):
        p_total = sum(counts.values())
        compounds = participant_compounds[participant]
        avg_compound = round(sum(compounds) / len(compounds), 4) if compounds else 0.0
        by_participant.append(
            {
                "participant": participant,
                "total_analyzed": p_total,
                "positive": counts["Positive"],
                "neutral": counts["Neutral"],
                "negative": counts["Negative"],
                "positive_percent": round((counts["Positive"] / p_total) * 100.0, 2)
                if p_total
                else 0.0,
                "neutral_percent": round((counts["Neutral"] / p_total) * 100.0, 2)
                if p_total
                else 0.0,
                "negative_percent": round((counts["Negative"] / p_total) * 100.0, 2)
                if p_total
                else 0.0,
                "average_compound": avg_compound,
            }
        )

    over_time = []
    for day_key in sorted(daily_counts.keys()):
        counts = daily_counts[day_key]
        comps = daily_compounds[day_key]
        over_time.append(
            {
                "date": day_key,
                "positive": counts["Positive"],
                "neutral": counts["Neutral"],
                "negative": counts["Negative"],
                "average_compound": round(sum(comps) / len(comps), 4) if comps else 0.0,
            }
        )

    multilingual_notes: List[str] = []
    if sinhala_count > 0 or tamil_count > 0 or singlish_count > 0:
        multilingual_notes.append(
            f"Detected non-English or mixed-script messages (Sinhala script: {sinhala_count}, "
            f"Tamil script: {tamil_count}, Singlish markers: {singlish_count}). "
            f"VADER baseline is English-calibrated, so sentiment on Sinhala, Singlish, and Tamil "
            f"messages is approximate and frequently defaults to Neutral."
        )
    else:
        multilingual_notes.append(
            "VADER is optimized for English text. Mixed-language (Sinhala, Singlish, Tamil) or "
            "sarcastic expressions may not be scored accurately."
        )

    return {
        "model_used": "vader_baseline",
        "multilingual_transformer_available": is_multilingual_transformer_available(),
        "total_analyzed_messages": analyzed_count,
        "distribution": distribution,
        "by_participant": by_participant,
        "over_time": over_time,
        "multilingual_detected": {
            "sinhala_script_messages": sinhala_count,
            "tamil_script_messages": tamil_count,
            "singlish_marker_messages": singlish_count,
        },
        "per_message_sentiment": per_message_sentiment,
        "limitations_notice": (
            "Sentiment and emotion scores are automated NLP estimates—not psychological diagnoses "
            "or definitive assessments of intent. Sarcasm and emojis alone are not treated as "
            "reliable emotional proof. " + " ".join(multilingual_notes)
        ),
        "emotion_summary": emotion_summary,
    }
