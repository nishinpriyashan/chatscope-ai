from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.nlp import (
    compute_emotion_analysis,
    compute_sentiment_analysis,
    compute_word_and_emoji_analysis,
    extract_tfidf_topics,
)


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample-data"


def _msg(mid: str, participant: str, ts: datetime, text: str):
    return {
        "id": mid,
        "participant": participant,
        "timestamp_dt": ts,
        "message": text,
        "message_type": "text",
        "is_system_message": False,
        "word_count": len(text.split()),
        "character_count": len(text),
    }


def test_vader_sentiment_and_multilingual_limitation_detection() -> None:
    msgs = [
        _msg("1", "Alex", datetime(2026, 3, 12, 9, 0), "This is awesome and super helpful!"),
        _msg("2", "Maya", datetime(2026, 3, 12, 9, 2), "This is terrible and broken."),
        _msg("3", "Kavindu", datetime(2026, 3, 12, 9, 4), "සුභ සැන්දෑවක් machan kohomada?"),
    ]
    emotion_res = compute_emotion_analysis(msgs)
    sent_res = compute_sentiment_analysis(msgs, emotion_summary=emotion_res)

    assert sent_res["model_used"] == "vader_baseline"
    assert sent_res["per_message_sentiment"]["1"] == "Positive"
    assert sent_res["per_message_sentiment"]["2"] == "Negative"
    assert sent_res["multilingual_detected"]["sinhala_script_messages"] == 1
    assert sent_res["multilingual_detected"]["singlish_marker_messages"] == 1
    assert "not psychological diagnoses" in sent_res["limitations_notice"]


def test_emotion_analysis_across_categories() -> None:
    msgs = [
        _msg("1", "Alex", datetime(2026, 3, 12, 10, 0), "Thank you so much for your help 🙏"),
        _msg("2", "Maya", datetime(2026, 3, 12, 10, 1), "I am so excited for tomorrow 🎉"),
        _msg("3", "Alex", datetime(2026, 3, 12, 10, 2), "Sorry, I am really sad about the delay 😢"),
        _msg("4", "Maya", datetime(2026, 3, 12, 10, 3), "Please send the file at 5 PM."),
    ]
    res = compute_emotion_analysis(msgs)
    assert res["per_message_emotion"]["1"] == "Gratitude"
    assert res["per_message_emotion"]["2"] == "Excitement"
    assert res["per_message_emotion"]["3"] == "Sadness"
    assert res["per_message_emotion"]["4"] is None
    assert len(res["distribution"]) == 8


def test_word_emoji_analysis_custom_stopwords_and_wordcloud() -> None:
    msgs = [
        _msg("1", "Alex", datetime(2026, 3, 12, 10, 0), "The architecture draft is solid 👍"),
        _msg("2", "Maya", datetime(2026, 3, 12, 10, 1), "Architecture draft review complete! 👍😊"),
        _msg("3", "Alex", datetime(2026, 3, 12, 10, 2), "Can we finalize the architecture draft?"),
    ]
    res = compute_word_and_emoji_analysis(
        msgs, custom_stopwords=["draft"], include_wordcloud_images=True
    )
    words_data = res["words"]
    emojis_data = res["emojis"]

    top_words = {w["word"]: w["count"] for w in words_data["top_words"]}
    assert "the" not in top_words
    assert "draft" not in top_words
    assert top_words["architecture"] == 3
    assert words_data["word_cloud_image"].startswith("data:image/png;base64,")
    assert len(words_data["common_questions"]) == 1

    assert emojis_data["total_emojis"] == 3
    assert emojis_data["top_emojis"][0]["emoji"] == "👍"


def test_tfidf_topic_extraction() -> None:
    msgs = [
        _msg("1", "Alex", datetime(2026, 3, 12, 10, 0), "PostgreSQL database migration schema ready"),
        _msg("2", "Maya", datetime(2026, 3, 12, 10, 1), "Database schema reviewed and approved"),
        _msg("3", "Alex", datetime(2026, 3, 12, 10, 2), "Running Alembic database migration now"),
    ]
    topics = extract_tfidf_topics(msgs, top_n=5)
    topic_terms = [t["topic"] for t in topics]
    assert any("database" in t for t in topic_terms)


def test_phase4_endpoints_and_external_ai_guardrail(
    client: TestClient, db_session: Session
) -> None:
    user = User(
        username="nlp_tester",
        email="nlp@example.com",
        hashed_password=hash_password("Pass1234!"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}

    raw = (SAMPLE_DIR / "sample_group_ios.txt").read_bytes()
    up = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("group.txt", raw, "text/plain")},
    )
    assert up.status_code == 201
    cid = up.json()["conversation"]["id"]

    proc = client.post(f"/api/v1/analysis/{cid}/process", headers=headers)
    assert proc.status_code == 200
    assert {"sentiment", "words", "emojis", "insights"}.issubset(
        set(proc.json()["generated_types"])
    )

    sent_resp = client.get(f"/api/v1/analysis/{cid}/sentiment", headers=headers)
    assert sent_resp.status_code == 200
    assert sent_resp.json()["data"]["model_used"] == "vader_baseline"

    words_resp = client.get(
        f"/api/v1/analysis/{cid}/words",
        headers=headers,
        params={"custom_stopwords": "branch,pull"},
    )
    assert words_resp.status_code == 200
    top_words = {w["word"] for w in words_resp.json()["data"]["top_words"]}
    assert "branch" not in top_words

    emojis_resp = client.get(f"/api/v1/analysis/{cid}/emojis", headers=headers)
    assert emojis_resp.status_code == 200
    assert emojis_resp.json()["data"]["total_emojis"] >= 1

    # External AI is disabled by server policy by default -> stays local_grounded
    insights_resp = client.get(
        f"/api/v1/analysis/{cid}/insights",
        headers=headers,
        params={"use_external_ai": "true"},
    )
    assert insights_resp.status_code == 200
    ins_data = insights_resp.json()["data"]
    assert ins_data["generation_mode"] == "local_grounded"
    assert ins_data["external_ai_status"] == "blocked_by_server_policy"
    assert len(ins_data["summary"]) > 10
