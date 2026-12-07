from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import status
from sqlalchemy.orm import Session

from app.analytics.category_classifier import compute_category_analytics
from app.analytics.general_stats import compute_general_stats
from app.analytics.participant_stats import compute_participant_stats
from app.analytics.response_time import compute_response_times
from app.analytics.time_analysis import compute_time_analysis
from app.core.exceptions import AppException
from app.models.analytics import AnalyticsResult
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.participant import Participant
from app.nlp.emotion import compute_emotion_analysis
from app.nlp.insights import compute_conversation_insights
from app.nlp.sentiment import compute_sentiment_analysis
from app.nlp.word_emoji import compute_word_and_emoji_analysis


def _load_owned_conversation(
    db: Session, user_id: str, conversation_id: str
) -> Conversation:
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
    return conv


def _load_normalized_messages(
    db: Session, conversation_id: str
) -> tuple[List[Dict[str, Any]], int]:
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
    normalized = [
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
        }
        for r in rows
    ]
    return normalized, len(participants)


def _apply_filters(
    messages: List[Dict[str, Any]],
    participant: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    category: Optional[str] = None,
) -> List[Dict[str, Any]]:
    filtered = messages
    if participant and participant.strip():
        target = participant.strip().lower()
        filtered = [
            m for m in filtered
            if m.get("participant") and str(m["participant"]).lower() == target
        ]
    if date_from is not None:
        cmp_from = date_from.replace(tzinfo=None) if date_from.tzinfo else date_from
        filtered = [
            m for m in filtered
            if m.get("timestamp_dt") is not None
            and (
                m["timestamp_dt"].replace(tzinfo=None)
                if m["timestamp_dt"].tzinfo
                else m["timestamp_dt"]
            )
            >= cmp_from
        ]
    if date_to is not None:
        cmp_to = date_to.replace(tzinfo=None) if date_to.tzinfo else date_to
        filtered = [
            m for m in filtered
            if m.get("timestamp_dt") is not None
            and (
                m["timestamp_dt"].replace(tzinfo=None)
                if m["timestamp_dt"].tzinfo
                else m["timestamp_dt"]
            )
            <= cmp_to
        ]
    if category and category.strip():
        target_cat = category.strip().lower()
        filtered = [
            m for m in filtered
            if m.get("category")
            and any(c.strip().lower() == target_cat for c in str(m["category"]).split(","))
        ]
    return filtered


def _upsert_analytics_record(
    db: Session,
    conversation_id: str,
    analytics_type: str,
    payload: Dict[str, Any],
) -> None:
    existing = (
        db.query(AnalyticsResult)
        .filter(
            AnalyticsResult.conversation_id == conversation_id,
            AnalyticsResult.analytics_type == analytics_type,
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if existing:
        existing.result_json = payload
        existing.generated_at = now
    else:
        db.add(
            AnalyticsResult(
                conversation_id=conversation_id,
                analytics_type=analytics_type,
                result_json=payload,
                generated_at=now,
            )
        )


def _compute_sentiment_and_emotion(messages: List[Dict[str, Any]]) -> tuple[Dict[str, Any], Dict[str, str], Dict[str, Optional[str]]]:
    emotion_res = compute_emotion_analysis(messages)
    per_msg_emotion = emotion_res.pop("per_message_emotion", {})
    sentiment_res = compute_sentiment_analysis(messages, emotion_summary=emotion_res)
    per_msg_sentiment = sentiment_res.pop("per_message_sentiment", {})
    return sentiment_res, per_msg_sentiment, per_msg_emotion


def process_conversation_analytics(
    db: Session,
    user_id: str,
    conversation_id: str,
    inactivity_minutes: int = 60,
) -> Dict[str, Any]:
    """Run all Phase 3 & Phase 4 analytics and NLP modules and persist results."""
    conv = _load_owned_conversation(db, user_id, conversation_id)
    messages, participant_count = _load_normalized_messages(db, conv.id)

    categories_result = compute_category_analytics(messages)
    per_message_labels = categories_result.pop("per_message_labels", {})

    sentiment_result, per_msg_sentiment, per_msg_emotion = _compute_sentiment_and_emotion(messages)

    updates = [
        {
            "id": m["id"],
            "category": per_message_labels.get(m["id"]),
            "sentiment": per_msg_sentiment.get(m["id"]),
            "emotion": per_msg_emotion.get(m["id"]),
        }
        for m in messages
        if m["id"] in per_message_labels
        or m["id"] in per_msg_sentiment
        or m["id"] in per_msg_emotion
    ]
    batch_size = 5000
    for start in range(0, len(updates), batch_size):
        db.bulk_update_mappings(Message, updates[start : start + batch_size])

    overview_result = compute_general_stats(messages, participant_count)
    response_result = compute_response_times(messages, inactivity_minutes=inactivity_minutes)
    participants_result = compute_participant_stats(
        messages,
        inactivity_minutes=inactivity_minutes,
        response_summary=response_result,
    )
    activity_result = compute_time_analysis(messages)
    word_emoji_result = compute_word_and_emoji_analysis(messages)
    insights_result = compute_conversation_insights(
        messages=messages,
        overview_data=overview_result,
        participants_data=participants_result,
        activity_data=activity_result,
        categories_data=categories_result,
        sentiment_data=sentiment_result,
        words_data=word_emoji_result["words"],
    )

    bundles = {
        "overview": overview_result,
        "participants": participants_result,
        "activity": activity_result,
        "categories": categories_result,
        "response_times": response_result,
        "sentiment": sentiment_result,
        "words": word_emoji_result["words"],
        "emojis": word_emoji_result["emojis"],
        "insights": insights_result,
    }
    for analytics_type, payload in bundles.items():
        _upsert_analytics_record(db, conv.id, analytics_type, payload)

    conv.processing_status = "analyzed"
    db.commit()

    return {
        "conversation_id": conv.id,
        "status": "analyzed",
        "inactivity_minutes": inactivity_minutes,
        "generated_types": list(bundles.keys()),
        "generated_at": datetime.now(timezone.utc),
    }


def get_analytics_module(
    db: Session,
    user_id: str,
    conversation_id: str,
    analytics_type: str,
    inactivity_minutes: int = 60,
    participant: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    category: Optional[str] = None,
    custom_stopwords: Optional[List[str]] = None,
    use_external_ai: bool = False,
    external_ai_provider: str = "auto",
) -> Dict[str, Any]:
    """Return requested analytics module, using cache when unfiltered or computing dynamically."""
    conv = _load_owned_conversation(db, user_id, conversation_id)
    has_custom_options = (
        any([participant, date_from, date_to, category, custom_stopwords])
        or inactivity_minutes != 60
        or use_external_ai
    )

    if not has_custom_options:
        cached = (
            db.query(AnalyticsResult)
            .filter(
                AnalyticsResult.conversation_id == conv.id,
                AnalyticsResult.analytics_type == analytics_type,
            )
            .first()
        )
        if cached is not None:
            return cached.result_json

        process_conversation_analytics(db, user_id, conv.id, inactivity_minutes=60)
        cached = (
            db.query(AnalyticsResult)
            .filter(
                AnalyticsResult.conversation_id == conv.id,
                AnalyticsResult.analytics_type == analytics_type,
            )
            .first()
        )
        if cached is not None:
            return cached.result_json

    messages, participant_count = _load_normalized_messages(db, conv.id)
    if category and any(m.get("category") is None for m in messages if not m.get("is_system_message")):
        cat_tmp = compute_category_analytics(messages)
        labels_map = cat_tmp.get("per_message_labels", {})
        for m in messages:
            if m["id"] in labels_map:
                m["category"] = labels_map[m["id"]]

    filtered = _apply_filters(
        messages,
        participant=participant,
        date_from=date_from,
        date_to=date_to,
        category=category,
    )
    effective_participants = len(
        {m["participant"] for m in filtered if m.get("participant") and not m.get("is_system_message")}
    ) or (0 if participant else participant_count)

    if analytics_type == "overview":
        return compute_general_stats(filtered, effective_participants)
    if analytics_type == "response_times":
        return compute_response_times(filtered, inactivity_minutes=inactivity_minutes)
    if analytics_type == "participants":
        resp = compute_response_times(filtered, inactivity_minutes=inactivity_minutes)
        return compute_participant_stats(
            filtered, inactivity_minutes=inactivity_minutes, response_summary=resp
        )
    if analytics_type == "activity":
        return compute_time_analysis(filtered)
    if analytics_type == "categories":
        res = compute_category_analytics(filtered)
        res.pop("per_message_labels", None)
        return res
    if analytics_type == "sentiment":
        sentiment_res, _, _ = _compute_sentiment_and_emotion(filtered)
        return sentiment_res
    if analytics_type == "words":
        return compute_word_and_emoji_analysis(
            filtered, custom_stopwords=custom_stopwords
        )["words"]
    if analytics_type == "emojis":
        return compute_word_and_emoji_analysis(
            filtered, include_wordcloud_images=False
        )["emojis"]
    if analytics_type == "insights":
        cat_res = compute_category_analytics(filtered)
        cat_res.pop("per_message_labels", None)
        sent_res, _, _ = _compute_sentiment_and_emotion(filtered)
        we_res = compute_word_and_emoji_analysis(
            filtered, custom_stopwords=custom_stopwords, include_wordcloud_images=False
        )
        resp_res = compute_response_times(filtered, inactivity_minutes=inactivity_minutes)
        return compute_conversation_insights(
            messages=filtered,
            overview_data=compute_general_stats(filtered, effective_participants),
            participants_data=compute_participant_stats(
                filtered, inactivity_minutes=inactivity_minutes, response_summary=resp_res
            ),
            activity_data=compute_time_analysis(filtered),
            categories_data=cat_res,
            sentiment_data=sent_res,
            words_data=we_res["words"],
            use_external_ai=use_external_ai,
            external_ai_provider=external_ai_provider,
        )

    raise AppException(
        message=f"Unsupported analytics type: {analytics_type}",
        status_code=status.HTTP_400_BAD_REQUEST,
        error_code="UNSUPPORTED_ANALYTICS_TYPE",
    )
