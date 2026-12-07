from pathlib import Path

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_authenticated_user
from app.core.exceptions import AppException
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.conversation import Conversation
from app.models.settings import UserSettings
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a new ChatScope AI user and provision default settings."""
    normalized_email = payload.email.lower().strip()
    existing_email = db.query(User).filter(User.email == normalized_email).first()
    if existing_email is not None:
        raise AppException(
            message="An account with this email already exists.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="EMAIL_ALREADY_REGISTERED",
        )

    existing_username = db.query(User).filter(User.username == payload.username).first()
    if existing_username is not None:
        raise AppException(
            message="This username is already taken.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="USERNAME_ALREADY_TAKEN",
        )

    user = User(
        username=payload.username,
        email=normalized_email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, extra_claims={"username": user.username})
    return TokenResponse(
        access_token=token,
        user=UserProfileResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login_user(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate user credentials and issue a signed JWT access token."""
    normalized_email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == normalized_email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise AppException(
            message="Invalid email or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="INVALID_CREDENTIALS",
        )

    token = create_access_token(user.id, extra_claims={"username": user.username})
    return TokenResponse(
        access_token=token,
        user=UserProfileResponse.model_validate(user),
    )


@router.get("/me", response_model=UserProfileResponse)
def get_me(
    current_user: User = Depends(require_authenticated_user),
) -> UserProfileResponse:
    """Return the authenticated user's profile."""
    return UserProfileResponse.model_validate(current_user)


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_my_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
) -> dict:
    """Permanently delete the authenticated user account, conversations, and report files."""
    convs = db.query(Conversation).filter(Conversation.user_id == current_user.id).all()
    for conv in convs:
        for rep in list(conv.reports):
            try:
                Path(rep.file_path).unlink(missing_ok=True)
            except OSError:
                pass

    db.delete(current_user)
    db.commit()
    return {"deleted": True}
