from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.analytics import (
    compute_category_analytics,
    compute_general_stats,
    compute_participant_stats,
    compute_response_times,
    compute_time_analysis,
)
from app.core.security import create_access_token, hash_password
from app.models.user import User


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample-data"


def _make_msg(
    msg_id: str,
    participant: str | None,
    ts: datetime | None,
    content: str,
    mtype: str = "text",
    is_system: bool = False,
):
    return {
        "id": msg_id,
        "participant": participant,
        "timestamp_dt": ts,
        "message": content,
        "message_type": mtype,
        "is_system_message": is_system,
        "word_count": 0 if is_system or mtype != "text" else len(content.split()),
        "character_count": len(content),
    }


def test_response_time_ignores_consecutive_same_sender_and_respects_window() -> None:
    msgs = [
        _make_msg("1", "Alex", datetime(2026, 3, 12, 10, 0, 0), "Hey Maya"),
        # Consecutive message by Alex 1 min later should NOT be treated as a reply
        _make_msg("2", "Alex", datetime(2026, 3, 12, 10, 1, 0), "Are you free?"),
        # Maya replies 4 minutes after Alex's second message (240s)
        _make_msg("3", "Maya", datetime(2026, 3, 12, 10, 5, 0), "Yes, free now!"),
        # Alex replies 100 minutes later -> outside 60m window, inside 1440m window
        _make_msg("4", "Alex", datetime(2026, 3, 12, 11, 45, 0), "Great, calling now"),
    ]

    res_60 = compute_response_times(msgs, inactivity_minutes=60)
    assert res_60["total_replies_analyzed"] == 1
    assert res_60["average_response_seconds"] == 240.0
    assert res_60["by_participant"]["Maya"]["fastest_response_seconds"] == 240.0

    res_1440 = compute_response_times(msgs, inactivity_minutes=1440)
    assert res_1440["total_replies_analyzed"] == 2
    assert res_1440["slowest_response_seconds"] == 6000.0


def test_category_classifier_supports_multilabel_and_neutral_fallback() -> None:
    msgs = [
        _make_msg(
            "1",
            "Alex",
            datetime(2026, 3, 12, 9, 0, 0),
            "Good morning! Thank you so much for sharing the schema, can we meet at 4 PM?",
        ),
        _make_msg(
            "2",
            "Maya",
            datetime(2026, 3, 12, 9, 5, 0),
            "Noted.",
        ),
    ]
    res = compute_category_analytics(msgs)
    labels_1 = res["per_message_labels"]["1"]
    assert "Greetings" in labels_1
    assert "Appreciation" in labels_1
    assert "Questions" in labels_1
    assert "Plans and arrangements" in labels_1

    labels_2 = res["per_message_labels"]["2"]
    assert "Other" in labels_2
    assert "Neutral messages" in labels_2


def test_time_analysis_heatmap_and_no_timestamp_fallback() -> None:
    msgs = [
        _make_msg("1", "Alex", datetime(2026, 3, 12, 9, 0, 0), "Morning"),
        _make_msg("2", "Maya", datetime(2026, 3, 14, 21, 30, 0), "Night weekend"),
    ]
    res = compute_time_analysis(msgs, inactivity_gap_hours=24.0)
    assert res["timestamped_message_count"] == 2
    assert len(res["hourly"]) == 24
    assert len(res["heatmap"]) == 7 * 24
    assert res["weekday_vs_weekend"]["weekday"] == 1
    assert res["weekday_vs_weekend"]["weekend"] == 1
    assert len(res["inactive_periods"]) == 1
    assert res["inactive_periods"][0]["duration_hours"] >= 60.0

    no_ts = compute_time_analysis([_make_msg("3", "Alex", None, "Undated message")])
    assert no_ts["timestamped_message_count"] == 0
    assert no_ts["note"] is not None


def test_general_and_participant_stats() -> None:
    msgs = [
        _make_msg("0", None, datetime(2026, 3, 12, 9, 0, 0), "Encrypted", "system", True),
        _make_msg("1", "Alex", datetime(2026, 3, 12, 9, 5, 0), "Hello Maya! Ready? 😄"),
        _make_msg("2", "Maya", datetime(2026, 3, 12, 9, 7, 0), "<Media omitted>", "media", False),
    ]
    gen = compute_general_stats(msgs, participants_count=2)
    assert gen["total_messages"] == 3
    assert gen["user_messages"] == 2
    assert gen["system_messages"] == 1
    assert gen["media_messages"] == 1

    resp = compute_response_times(msgs, inactivity_minutes=60)
    part = compute_participant_stats(msgs, inactivity_minutes=60, response_summary=resp)
    assert part["communication_summary"]["most_emojis"] == "Alex"
    assert part["communication_summary"]["most_questions"] == "Alex"


def test_phase3_analysis_endpoints_and_isolation(
    client: TestClient, db_session: Session
) -> None:
    user_a = User(
        username="p3_user_a",
        email="p3a@example.com",
        hashed_password=hash_password("Pass1234!"),
    )
    user_b = User(
        username="p3_user_b",
        email="p3b@example.com",
        hashed_password=hash_password("Pass1234!"),
    )
    db_session.add_all([user_a, user_b])
    db_session.commit()
    db_session.refresh(user_a)
    db_session.refresh(user_b)

    headers_a = {"Authorization": f"Bearer {create_access_token(user_a.id)}"}
    headers_b = {"Authorization": f"Bearer {create_access_token(user_b.id)}"}

    raw = (SAMPLE_DIR / "sample_1on1_android.txt").read_bytes()
    up = client.post(
        "/api/v1/conversations/upload",
        headers=headers_a,
        files={"file": ("chat.txt", raw, "text/plain")},
    )
    assert up.status_code == 201
    cid = up.json()["conversation"]["id"]

    proc = client.post(
        f"/api/v1/analysis/{cid}/process",
        headers=headers_a,
        json={"inactivity_minutes": 60},
    )
    assert proc.status_code == 200
    assert proc.json()["status"] == "analyzed"
    assert {
        "overview",
        "participants",
        "activity",
        "categories",
        "response_times",
    }.issubset(set(proc.json()["generated_types"]))

    for endpoint in ("overview", "participants", "activity", "categories", "response-times"):
        resp = client.get(f"/api/v1/analysis/{cid}/{endpoint}", headers=headers_a)
        assert resp.status_code == 200
        assert resp.json()["conversation_id"] == cid

    # Verify participant filter works dynamically
    filtered_overview = client.get(
        f"/api/v1/analysis/{cid}/overview",
        headers=headers_a,
        params={"participant": "Alex Carter"},
    )
    assert filtered_overview.status_code == 200
    assert filtered_overview.json()["data"]["total_participants"] == 1

    # Cross-user access denied
    assert client.get(f"/api/v1/analysis/{cid}/overview", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/analysis/{cid}/process", headers=headers_b).status_code == 404
