from fastapi import APIRouter, Depends, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.report import (
    GenerateReportRequest,
    ReportListResponse,
    ReportSummarySchema,
)
from app.services.report_service import (
    generate_conversation_report,
    list_conversation_reports,
    resolve_report_download,
)

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post(
    "/{conversation_id}/generate",
    response_model=ReportSummarySchema,
    status_code=status.HTTP_201_CREATED,
)
def generate_report(
    conversation_id: str,
    payload: GenerateReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportSummarySchema:
    """Generate a PDF, CSV, or Excel report for a conversation."""
    return generate_conversation_report(
        db=db,
        user_id=current_user.id,
        conversation_id=conversation_id,
        report_type=payload.report_type,
        sections=payload.sections,
        inactivity_minutes=payload.inactivity_minutes,
    )


@router.get("/{conversation_id}", response_model=ReportListResponse)
def list_reports(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportListResponse:
    """List generated reports for a conversation."""
    return list_conversation_reports(
        db=db,
        user_id=current_user.id,
        conversation_id=conversation_id,
    )


@router.get("/{report_id}/download")
def download_report(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    """Download a generated report artifact owned by the current user."""
    file_path, media_type, download_name = resolve_report_download(
        db=db,
        user_id=current_user.id,
        report_id=report_id,
    )
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=download_name,
    )
