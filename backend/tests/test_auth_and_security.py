from pathlib import Path
import time

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.conversation import Conversation
from app.models.user import User


def test_register_login_me_and_account_deletion(
    client: TestClient, db_session: Session
) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": "demo_dev",
            "email": "demo@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Duplicate email fails with 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "username": "other_user",
            "email": "demo@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert dup.status_code == 409

    # Wrong password returns 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "demo@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login returns token
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "demo@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["username"] == "demo_dev"

    # /me returns profile & security headers are attached
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "demo@example.com"
    assert me.headers["x-content-type-options"] == "nosniff"
    assert me.headers["x-frame-options"] == "DENY"

    # Unauthenticated /me returns 401
    assert client.get("/api/v1/auth/me").status_code == 401

    # Delete account cascades
    del_resp = client.delete("/api/v1/auth/me", headers=headers)
    assert del_resp.status_code == 200
    assert db_session.query(User).filter(User.email == "demo@example.com").count() == 0


def test_settings_and_privacy_purge_and_temp_cleanup(
    client: TestClient,
    db_session: Session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    settings = get_settings()
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    stale_file = upload_dir / "stale.txt"
    stale_file.write_text("old temp", encoding="utf-8")
    # Backdate mtime by 48 hours
    old_ts = time.time() - (48 * 3600)
    import os

    os.utime(stale_file, (old_ts, old_ts))
    monkeypatch.setattr(settings, "UPLOAD_STORAGE_DIR", str(upload_dir))

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": "privacy_user",
            "email": "privacy@example.com",
            "password": "StrongPassword123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Settings GET & PUT
    get_s = client.get("/api/v1/settings", headers=headers)
    assert get_s.status_code == 200
    assert get_s.json()["default_inactivity_minutes"] == 60

    put_s = client.put(
        "/api/v1/settings",
        headers=headers,
        json={
            "default_inactivity_minutes": 30,
            "allow_external_ai": True,
            "custom_stopwords": ["Machan", "bro", "machan"],
            "preferred_date_order": "dmy",
        },
    )
    assert put_s.status_code == 200
    assert put_s.json()["default_inactivity_minutes"] == 30
    assert put_s.json()["custom_stopwords"] == ["bro", "machan"]

    # Upload a chat then purge all conversations
    up = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={
            "file": (
                "chat.txt",
                b"12/03/2026, 10:00 - Alice: Hi!\n12/03/2026, 10:01 - Bob: Hello!",
                "text/plain",
            )
        },
    )
    assert up.status_code == 201
    assert db_session.query(Conversation).count() == 1

    purge = client.post("/api/v1/privacy/purge-conversations", headers=headers)
    assert purge.status_code == 200
    assert purge.json()["deleted_conversations"] == 1
    assert db_session.query(Conversation).count() == 0

    # Temp file cleanup removes stale file
    cleanup = client.post("/api/v1/privacy/cleanup-temp-files", headers=headers)
    assert cleanup.status_code == 200
    assert cleanup.json()["removed_files"] == 1
    assert not stale_file.exists()


def test_require_auth_enforcement_and_rate_limiting(
    client: TestClient, monkeypatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "REQUIRE_AUTH", True)
    assert client.get("/api/v1/conversations").status_code == 401
    monkeypatch.setattr(settings, "REQUIRE_AUTH", False)

    # Rate limit test with tight threshold of 2 POST auth requests per minute
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_PER_MINUTE", 2)
    r1 = client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "bad"})
    r2 = client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "bad"})
    r3 = client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "bad"})
    assert r1.status_code == 401
    assert r2.status_code == 401
    assert r3.status_code == 429
    assert r3.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
