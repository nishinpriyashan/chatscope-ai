from datetime import datetime
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_-]{3,64}$")


class RegisterRequest(BaseModel):
    """User registration payload."""

    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        cleaned = v.strip()
        if not _USERNAME_RE.match(cleaned):
            raise ValueError(
                "Username must be 3-64 characters using letters, numbers, underscores, or hyphens."
            )
        return cleaned


class LoginRequest(BaseModel):
    """User login payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserProfileResponse(BaseModel):
    """Public profile returned for the authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access token and user profile payload."""

    access_token: str
    token_type: str = "bearer"
    user: UserProfileResponse
