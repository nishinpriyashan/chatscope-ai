from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.models import Conversation, Message, Participant, User, UserSettings


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "ChatScope AI"
    assert data["database_connected"] is True


def test_v1_capabilities_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/system/capabilities")
    assert response.status_code == 200
    data = response.json()
    assert data["max_upload_size_mb"] == 25
    assert data["external_ai_enabled"] is False
    assert data["phases"][0]["phase"] == 1
    assert data["phases"][0]["status"] == "completed"


def test_password_hashing_and_jwt_roundtrip() -> None:
    hashed = hash_password("StrongPass!2026")
    assert hashed != "StrongPass!2026"
    assert verify_password("StrongPass!2026", hashed)
    assert not verify_password("WrongPass", hashed)

    token = create_access_token("user-123", extra_claims={"role": "owner"})
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "user-123"
    assert decoded["role"] == "owner"


def test_database_cascade_deletion(db_session: Session) -> None:
    user = User(
        username="alex_test",
        email="alex@example.com",
        hashed_password=hash_password("Secret123!"),
    )
    db_session.add(user)
    db_session.flush()

    settings = UserSettings(user_id=user.id, default_inactivity_minutes=30)
    conv = Conversation(
        user_id=user.id,
        title="Sample Chat",
        original_filename="sample.txt",
        processing_status="completed",
        total_messages=1,
    )
    db_session.add_all([settings, conv])
    db_session.flush()

    participant = Participant(
        conversation_id=conv.id,
        display_name="Alex",
        total_messages=1,
        total_words=2,
    )
    db_session.add(participant)
    db_session.flush()

    msg = Message(
        conversation_id=conv.id,
        participant_id=participant.id,
        timestamp=datetime.now(timezone.utc),
        content="Hello world",
        message_type="text",
        word_count=2,
        character_count=11,
    )
    db_session.add(msg)
    db_session.commit()

    assert db_session.query(Message).count() == 1
    assert db_session.query(Participant).count() == 1

    db_session.delete(conv)
    db_session.commit()

    assert db_session.query(Conversation).count() == 0
    assert db_session.query(Participant).count() == 0
    assert db_session.query(Message).count() == 0
