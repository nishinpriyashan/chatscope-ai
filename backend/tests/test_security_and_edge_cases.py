from pathlib import Path
import time

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.models.report import Report
from app.models.user import User
from app.parser import parse_whatsapp_bytes


def test_sql_injection_and_path_traversal_protections(
    client: TestClient, db_session: Session
) -> None:
    user = User(
        username="sec_user",
        email="sec@example.com",
        hashed_password=hash_password("SecPass123!"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}

    # SQL injection payload in search query must safely return 0 results without error
    resp = client.get(
        "/api/v1/conversations",
        headers=headers,
        params={"search": "'; DROP TABLE conversations; --"},
    )
    assert resp.status_code == 200
    assert resp.json()["total"] == 0

    # Upload a chat and inject a traversal report path directly in DB -> download must deny
    up = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={
            "file": (
                "chat.txt",
                b"12/03/2026, 10:00 - Alice: Test\n12/03/2026, 10:01 - Bob: Ok",
                "text/plain",
            )
        },
    )
    assert up.status_code == 201
    cid = up.json()["conversation"]["id"]

    bad_report = Report(
        conversation_id=cid,
        report_type="pdf",
        file_path=str(Path("C:/Windows/System32/drivers/etc/hosts")),
    )
    db_session.add(bad_report)
    db_session.commit()
    db_session.refresh(bad_report)

    dl_resp = client.get(f"/api/v1/reports/{bad_report.id}/download", headers=headers)
    assert dl_resp.status_code == 404


def test_timestamp_less_conversation_full_pipeline_and_reports(
    client: TestClient,
    db_session: Session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "REPORT_STORAGE_DIR", str(tmp_path / "reports"))

    user = User(
        username="nots_user",
        email="nots@example.com",
        hashed_password=hash_password("SecPass123!"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}

    up = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("nots.txt", b"Alice: Hello!\nBob: Hi there!", "text/plain")},
        data={"confirm_low_confidence": "true"},
    )
    assert up.status_code == 201
    cid = up.json()["conversation"]["id"]

    proc = client.post(f"/api/v1/analysis/{cid}/process", headers=headers)
    assert proc.status_code == 200

    pdf = client.post(
        f"/api/v1/reports/{cid}/generate",
        headers=headers,
        json={"report_type": "pdf"},
    )
    assert pdf.status_code == 201


def test_parser_performance_on_2000_messages() -> None:
    lines = [
        f"12/03/2026, {10 + (i // 60) % 10:02d}:{i % 60:02d} - User{i % 3}: Message number {i} testing throughput"
        for i in range(2000)
    ]
    payload = "\n".join(lines).encode("utf-8")
    t0 = time.perf_counter()
    parsed = parse_whatsapp_bytes(payload)
    elapsed = time.perf_counter() - t0
    assert len(parsed.messages) == 2000
    assert elapsed < 3.0


def test_5mb_upload_end_to_end_under_15s(
    client: TestClient, db_session: Session
) -> None:
    user = User(
        username="bulk_user",
        email="bulk@example.com",
        hashed_password=hash_password("SecPass123!"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}

    # ~5 MB synthetic WhatsApp export (~65,000 messages)
    sample_line = "12/03/2026, 10:15 - Alex Carter: Checking upload throughput on a realistic 5MB chat export!\n"
    repeat_count = (5 * 1024 * 1024) // len(sample_line.encode("utf-8"))
    payload = (sample_line * repeat_count).encode("utf-8")

    t0 = time.perf_counter()
    resp = client.post(
        "/api/v1/conversations/upload",
        headers=headers,
        files={"file": ("large_chat.txt", payload, "text/plain")},
    )
    elapsed = time.perf_counter() - t0
    assert resp.status_code == 201
    assert resp.json()["conversation"]["total_messages"] == repeat_count
    assert elapsed < 15.0
