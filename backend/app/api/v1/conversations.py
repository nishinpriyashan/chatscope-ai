from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import AppException
from app.database.session import get_db
from app.models.user import User
from app.schemas.conversation import (
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationUploadResponse,
    DeleteConversationResponse,
)
from app.services.conversation_service import (
    delete_user_conversation,
    get_user_conversation_detail,
    list_user_conversations,
    process_uploaded_conversation,
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])

_THIS_FILE = Path(__file__).resolve()
_SAMPLE_DIR = (
    _THIS_FILE.parents[3] / "sample-data"
    if (_THIS_FILE.parents[3] / "sample-data").exists()
    else _THIS_FILE.parents[4] / "sample-data"
)
_ALLOWED_SAMPLES = {
    "1on1_android": "sample_1on1_android.txt",
    "group_ios": "sample_group_ios.txt",
    "multilingual_singlish": "sample_multilingual_singlish.txt",
}


@router.post("/upload", response_model=ConversationUploadResponse)
async def upload_conversation(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    date_order: str = Form(default="auto"),
    confirm_low_confidence: bool = Form(default=False),
    preview_only: bool = Form(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload, validate, parse, and store a WhatsApp exported .txt conversation."""
    raw_bytes = await file.read()
    response_model, status_code = process_uploaded_conversation(
        db=db,
        user_id=current_user.id,
        filename=file.filename,
        raw_bytes=raw_bytes,
        title=title,
        date_order=date_order,
        confirm_low_confidence=confirm_low_confidence,
        preview_only=preview_only,
    )
    return JSONResponse(
        status_code=status_code,
        content=response_model.model_dump(mode="json"),
    )


@router.post("/sample/{sample_id}", response_model=ConversationUploadResponse, status_code=status.HTTP_201_CREATED)
def import_sample_conversation(
    sample_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Parse and import a built-in synthetic sample conversation for testing."""
    filename = _ALLOWED_SAMPLES.get(sample_id)
    if not filename:
        raise AppException(
            message="Unknown sample conversation identifier.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="SAMPLE_NOT_FOUND",
        )
    sample_path = _SAMPLE_DIR / filename
    if not sample_path.exists():
        raise AppException(
            message="Sample file is unavailable on disk.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="SAMPLE_NOT_FOUND",
        )
    raw_bytes = sample_path.read_bytes()
    response_model, status_code = process_uploaded_conversation(
        db=db,
        user_id=current_user.id,
        filename=filename,
        raw_bytes=raw_bytes,
        confirm_low_confidence=True,
    )
    return JSONResponse(
        status_code=status_code,
        content=response_model.model_dump(mode="json"),
    )


@router.get("", response_model=ConversationListResponse)
def list_conversations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationListResponse:
    """List paginated conversations owned by the authenticated user."""
    return list_user_conversations(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
    )


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation_detail(
    conversation_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationDetailResponse:
    """Fetch conversation metadata, participants, and paginated normalized messages."""
    return get_user_conversation_detail(
        db=db,
        user_id=current_user.id,
        conversation_id=conversation_id,
        page=page,
        page_size=page_size,
    )


@router.delete("/{conversation_id}", response_model=DeleteConversationResponse)
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DeleteConversationResponse:
    """Permanently delete a conversation and all associated messages and analytics."""
    delete_user_conversation(
        db=db,
        user_id=current_user.id,
        conversation_id=conversation_id,
    )
    return DeleteConversationResponse(deleted=True, conversation_id=conversation_id)
