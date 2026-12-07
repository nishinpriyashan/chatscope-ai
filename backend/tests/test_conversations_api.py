from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.participant import Participant
from app.models.user import User


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample-data"


def _create_user_and_headers(db: Session, username: str, email: str) -> dict[str, str]:
    user = User(
        username=username,
        email=email,
        hashed_password=hash_password("TestPass123!"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}


def test_upload_list_detail_and_delete_conversation(
    client: TestClient, db_session: Session
) -> None:
    headers = _create_user_and_headers(db_session, "alice", "alice@example.com")
    sample_bytes = (SAMPLE_DIR / "sample_1on1_android.txt").read_bytes()

    upload_resp = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("my_chat.txt", sample_bytes, "text/plain")},
        data={"title": "Alex & Maya Chat"},
    )
    assert upload_resp.status_code == 201
    payload = upload_resp.json()
    assert payload["status"] == "saved"
    assert payload["conversation"]["title"] == "Alex & Maya Chat"
    assert payload["parser_report"]["confidence"] >= 0.85
    conv_id = payload["conversation"]["id"]

    # List conversations
    list_resp = client.get("/api/v1/conversations", headers=headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Get conversation detail & messages
    detail_resp = client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert len(detail["participants"]) == 2
    assert detail["total_messages"] == len(detail["messages"])

    # Delete conversation and verify cascade
    del_resp = client.delete(f"/api/v1/conversations/{conv_id}", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    assert db_session.query(Conversation).count() == 0
    assert db_session.query(Participant).count() == 0
    assert db_session.query(Message).count() == 0


def test_upload_validation_errors(client: TestClient, db_session: Session) -> None:
    headers = _create_user_and_headers(db_session, "bob", "bob@example.com")

    # Wrong extension
    bad_ext = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("malware.exe", b"hello", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400
    assert bad_ext.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"

    # Empty file
    empty_resp = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty_resp.status_code == 400
    assert empty_resp.json()["error"]["code"] == "EMPTY_FILE"

    # Oversized file
    settings = get_settings()
    oversized = b"a" * (settings.max_upload_size_bytes + 10)
    big_resp = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("huge.txt", oversized, "text/plain")},
    )
    assert big_resp.status_code == 413
    assert big_resp.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_low_confidence_confirmation_flow(
    client: TestClient, db_session: Session
) -> None:
    headers = _create_user_and_headers(db_session, "carol", "carol@example.com")
    raw = b"Alice: Hello!\nBob: Hi there, no timestamps here."

    first_resp = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("no_ts.txt", raw, "text/plain")},
    )
    assert first_resp.status_code == 200
    assert first_resp.json()["status"] == "confirmation_required"
    assert first_resp.json()["conversation"] is None
    assert db_session.query(Conversation).count() == 0

    confirm_resp = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("no_ts.txt", raw, "text/plain")},
        data={"confirm_low_confidence": "true"},
    )
    assert confirm_resp.status_code == 201
    assert confirm_resp.json()["status"] == "saved"
    assert db_session.query(Conversation).count() == 1


def test_user_isolation_prevents_cross_user_access(
    client: TestClient, db_session: Session
) -> None:
    user_a_headers = _create_user_and_headers(db_session, "user_a", "a@example.com")
    user_b_headers = _create_user_and_headers(db_session, "user_b", "b@example.com")
    sample_bytes = (SAMPLE_DIR / "sample_group_ios.txt").read_bytes()

    resp = client.post(
        "/api/v1/conversations/upload",
        headers=user_a_headers,
        files={"file": ("group.txt", sample_bytes, "text/plain")},
    )
    assert resp.status_code == 201
    conv_id = resp.json()["conversation"]["id"]

    # User B sees 0 conversations and gets 404 on detail & delete
    assert client.get("/api/v1/conversations", headers=user_b_headers).json()["total"] == 0
    assert client.get(f"/api/v1/conversations/{conv_id}", headers=user_b_headers).status_code == 404
    assert client.delete(f"/api/v1/conversations/{conv_id}", headers=user_b_headers).status_code == 404


def test_import_synthetic_sample_endpoint(
    client: TestClient, db_session: Session
) -> None:
    headers = _create_user_and_headers(db_session, "dave", "dave@example.com")
    resp = client.post("/api/v1/conversations/sample/multilingual_singlish", headers=headers)
    assert resp.status_code == 201
    assert resp.json()["status"] == "saved"
    assert resp.json()["conversation"]["total_messages"] == 4
