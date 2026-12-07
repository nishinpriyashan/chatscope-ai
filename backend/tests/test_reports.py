from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.models.user import User


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample-data"


def test_generate_list_and_download_pdf_csv_xlsx_reports(
    client: TestClient,
    db_session: Session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "REPORT_STORAGE_DIR", str(tmp_path / "reports"))

    user_a = User(
        username="rep_user_a",
        email="repa@example.com",
        hashed_password=hash_password("Pass1234!"),
    )
    user_b = User(
        username="rep_user_b",
        email="repb@example.com",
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

    # 1. Generate full PDF report
    pdf_resp = client.post(
        f"/api/v1/reports/{cid}/generate",
        headers=headers_a,
        json={"report_type": "pdf"},
    )
    assert pdf_resp.status_code == 201
    pdf_id = pdf_resp.json()["id"]

    pdf_dl = client.get(f"/api/v1/reports/{pdf_id}/download", headers=headers_a)
    assert pdf_dl.status_code == 200
    assert pdf_dl.headers["content-type"].startswith("application/pdf")
    assert pdf_dl.content[:4] == b"%PDF"

    # 2. Generate custom-section PDF
    custom_pdf = client.post(
        f"/api/v1/reports/{cid}/generate",
        headers=headers_a,
        json={
            "report_type": "pdf",
            "sections": ["cover_page", "general_statistics", "methodology_and_limitations"],
        },
    )
    assert custom_pdf.status_code == 201

    # 3. Generate CSV export
    csv_resp = client.post(
        f"/api/v1/reports/{cid}/generate",
        headers=headers_a,
        json={"report_type": "csv"},
    )
    assert csv_resp.status_code == 201
    csv_dl = client.get(
        f"/api/v1/reports/{csv_resp.json()['id']}/download", headers=headers_a
    )
    assert csv_dl.status_code == 200
    assert "Alex Carter" in csv_dl.text

    # 4. Generate Excel (.xlsx) workbook
    xlsx_resp = client.post(
        f"/api/v1/reports/{cid}/generate",
        headers=headers_a,
        json={"report_type": "xlsx"},
    )
    assert xlsx_resp.status_code == 201
    xlsx_dl = client.get(
        f"/api/v1/reports/{xlsx_resp.json()['id']}/download", headers=headers_a
    )
    assert xlsx_dl.status_code == 200
    wb = load_workbook(BytesIO(xlsx_dl.content))
    assert set(wb.sheetnames) == {
        "Overview",
        "Participants",
        "Categories",
        "Sentiment",
        "Messages",
    }

    # 5. List reports
    list_resp = client.get(f"/api/v1/reports/{cid}", headers=headers_a)
    assert list_resp.status_code == 200
    assert len(list_resp.json()["items"]) == 4

    # 6. Cross-user isolation
    assert client.get(f"/api/v1/reports/{cid}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/reports/{pdf_id}/download", headers=headers_b).status_code == 404
