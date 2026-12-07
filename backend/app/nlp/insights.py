from typing import Any, Dict, List, Optional

import httpx
from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.config import get_settings
from app.nlp.word_emoji import get_stopwords


def extract_tfidf_topics(
    messages: List[Dict[str, Any]],
    custom_stopwords: Optional[List[str]] = None,
    top_n: int = 8,
) -> List[Dict[str, Any]]:
    """Extract key discussion terms/topics locally using TF-IDF scoring."""
    docs = [
        str(m.get("message", "")).strip()
        for m in messages
        if not m.get("is_system_message")
        and m.get("message_type") == "text"
        and len(str(m.get("message", "")).strip()) >= 3
    ]
    if not docs:
        return []

    stop_list = sorted(w for w in get_stopwords(custom_stopwords) if "'" not in w)
    try:
        vectorizer = TfidfVectorizer(
            stop_words=stop_list,
            ngram_range=(1, 2),
            max_features=200,
            token_pattern=r"(?u)\b[a-zA-Z\u0D80-\u0DFF\u0B80-\u0BFF]{2,}\b",
        )
        matrix = vectorizer.fit_transform(docs)
        feature_names = vectorizer.get_feature_names_out()
        mean_scores = matrix.mean(axis=0).A1
        ranked = sorted(
            zip(feature_names, mean_scores),
            key=lambda item: item[1],
            reverse=True,
        )[:top_n]
        return [
            {"topic": str(term), "score": round(float(score), 4)}
            for term, score in ranked
            if score > 0
        ]
    except ValueError:
        return []


def _detect_activity_changes(activity_data: Dict[str, Any]) -> List[str]:
    daily = activity_data.get("daily", [])
    changes: List[str] = []
    if len(daily) >= 4:
        mid = len(daily) // 2
        first_avg = sum(d["count"] for d in daily[:mid]) / max(1, mid)
        second_avg = sum(d["count"] for d in daily[mid:]) / max(1, len(daily) - mid)
        if first_avg > 0:
            pct = ((second_avg - first_avg) / first_avg) * 100.0
            direction = "increased" if pct >= 0 else "decreased"
            changes.append(
                f"Daily message volume {direction} by {abs(pct):.1f}% in the second half of the timeline "
                f"({first_avg:.1f} vs {second_avg:.1f} msgs/day)."
            )
    most_active = activity_data.get("most_active_dates", [])
    if most_active:
        top_day = most_active[0]
        changes.append(
            f"Peak daily activity occurred on {top_day['date']} with {top_day['count']} messages."
        )
    return changes


def _synthesize_external_ai_summary(
    metrics_payload: Dict[str, Any],
    provider: str,
) -> Optional[Dict[str, str]]:
    """
    Optionally call OpenAI or Gemini using aggregated metrics only (data minimization).

    Returns None on missing keys or API error so callers fall back gracefully.
    """
    settings = get_settings()
    prompt = (
        "You are summarizing quantitative WhatsApp conversation analytics for a user. "
        "Base your response strictly on the provided aggregated metrics. "
        "Do NOT infer psychological disorders, romantic compatibility, cheating, or hidden motives. "
        "Keep the summary factual, neutral, and concise (3-5 sentences).\n\n"
        f"Metrics JSON: {metrics_payload}"
    )

    use_openai = provider in {"auto", "openai"} and bool(settings.OPENAI_API_KEY)
    use_gemini = provider in {"auto", "gemini"} and bool(settings.GEMINI_API_KEY)

    if provider == "openai" or (use_openai and provider == "auto"):
        if not settings.OPENAI_API_KEY:
            return None
        try:
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 250,
                    "temperature": 0.2,
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
            return {"provider": "openai", "summary": text}
        except Exception:
            return None

    if use_gemini:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            )
            resp = httpx.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=15.0,
            )
            resp.raise_for_status()
            text = (
                resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            )
            return {"provider": "gemini", "summary": text}
        except Exception:
            return None

    return None


def compute_conversation_insights(
    messages: List[Dict[str, Any]],
    overview_data: Dict[str, Any],
    participants_data: Dict[str, Any],
    activity_data: Dict[str, Any],
    categories_data: Dict[str, Any],
    sentiment_data: Dict[str, Any],
    words_data: Dict[str, Any],
    use_external_ai: bool = False,
    external_ai_provider: str = "auto",
) -> Dict[str, Any]:
    """Generate metric-grounded insights, TF-IDF topics, and optional external AI summary."""
    settings = get_settings()
    participants = participants_data.get("participants", [])
    comm = participants_data.get("communication_summary", {})
    topics = extract_tfidf_topics(messages)
    activity_changes = _detect_activity_changes(activity_data)

    highlights: List[str] = []
    if participants:
        top_p = participants[0]
        highlights.append(
            f"{top_p['participant']} sent {top_p['percentage_of_messages']}% of all user messages "
            f"({top_p['total_messages']} messages, {top_p['total_words']} words)."
        )

    day_periods = activity_data.get("day_periods", [])
    if day_periods:
        peak_period = max(day_periods, key=lambda d: d["count"])
        if peak_period["count"] > 0:
            highlights.append(
                f"Highest message activity occurred during {peak_period['period'].lower()} hours "
                f"({peak_period['count']} messages)."
            )

    top_cats = [
        c["category"]
        for c in categories_data.get("categories", [])
        if c["category"] not in {"Other", "Neutral messages"}
    ][:3]
    if top_cats:
        highlights.append(
            f"Frequent communication categories included {', '.join(top_cats)}."
        )

    sentiment_dist = sentiment_data.get("distribution", [])
    if sentiment_dist:
        dominant_sent = max(sentiment_dist, key=lambda s: s["count"])
        if dominant_sent["count"] > 0:
            highlights.append(
                f"Automated sentiment estimation classified {dominant_sent['percentage']}% of text messages "
                f"as {dominant_sent['sentiment']}."
            )

    if comm.get("most_conversation_initiations"):
        highlights.append(
            f"{comm['most_conversation_initiations']} initiated conversations most frequently."
        )

    local_summary = " ".join(highlights) if highlights else (
        "Not enough text messages were available to generate conversation highlights."
    )

    minimized_metrics = {
        "total_user_messages": overview_data.get("user_messages"),
        "total_participants": overview_data.get("total_participants"),
        "duration": overview_data.get("conversation_duration"),
        "top_participants": [
            {"share_percent": p["percentage_of_messages"], "messages": p["total_messages"]}
            for p in participants[:5]
        ],
        "top_categories": top_cats,
        "top_topics": [t["topic"] for t in topics[:6]],
        "activity_changes": activity_changes,
    }

    generation_mode = "local_grounded"
    ai_summary_text = local_summary
    external_ai_status = "disabled"

    if use_external_ai:
        if not settings.ENABLE_EXTERNAL_AI:
            external_ai_status = "blocked_by_server_policy"
        else:
            ext_result = _synthesize_external_ai_summary(
                minimized_metrics, provider=external_ai_provider
            )
            if ext_result:
                generation_mode = ext_result["provider"]
                ai_summary_text = ext_result["summary"]
                external_ai_status = f"generated_via_{ext_result['provider']}"
            else:
                external_ai_status = "fallback_to_local_unavailable_key"

    return {
        "generation_mode": generation_mode,
        "external_ai_status": external_ai_status,
        "ai_generated_label": (
            f"AI-Generated Summary ({generation_mode})"
            if generation_mode != "local_grounded"
            else "Automated Metric-Grounded Summary (Local NLP)"
        ),
        "summary": ai_summary_text,
        "highlights": highlights,
        "topics": topics,
        "activity_changes": activity_changes,
        "repeated_expressions": words_data.get("repeated_expressions", [])[:8],
        "communication_patterns": {
            "most_active_participant": participants[0]["participant"] if participants else None,
            "most_questions": comm.get("most_questions"),
            "most_initiations": comm.get("most_conversation_initiations"),
            "highest_response_rate": comm.get("highest_response_rate"),
        },
        "data_minimization_note": (
            "Raw private messages are never transmitted externally by default. "
            "Optional external AI synthesis sends only aggregated counts and topic keywords."
        ),
    }
