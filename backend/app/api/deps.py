import secrets
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_access_token, hash_password
from app.database.session import get_db
from app.models.settings import UserSettings
from app.models.user import User

DEFAULT_WORKSPACE_USERNAME = "workspace_user"
DEFAULT_WORKSPACE_EMAIL = "workspace@chatscope.local"


def _get_or_create_workspace_user(db: Session) -> User:
    """Return the local workspace user when REQUIRE_AUTH is disabled."""
    user = db.query(User).filter(User.email == DEFAULT_WORKSPACE_EMAIL).first()
    if user is None:
        user = User(
            username=DEFAULT_WORKSPACE_USERNAME,
            email=DEFAULT_WORKSPACE_EMAIL,
            hashed_password=hash_password(secrets.token_urlsafe(32)),
        )
        db.add(user)
        db.flush()
        db.add(UserSettings(user_id=user.id))
        db.commit()
        db.refresh(user)
    return user


def _resolve_jwt_user(authorization: Optional[str], db: Session) -> User:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format.",
        )
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        )
    user = db.query(User).filter(User.id == str(payload["sub"])).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists.",
        )
    return user


def require_authenticated_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Strictly require a valid Bearer JWT token."""
    return _resolve_jwt_user(authorization, db)


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Resolve authenticated user from Bearer JWT, or local workspace if REQUIRE_AUTH=False."""
    if authorization:
        return _resolve_jwt_user(authorization, db)

    settings = get_settings()
    if settings.REQUIRE_AUTH:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return _get_or_create_workspace_user(db)
