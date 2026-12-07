import uuid
from datetime import datetime, timezone
from typing import List

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserSettings(Base):
    """User-configurable analytics and privacy preferences."""

    __tablename__ = "user_settings"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    default_inactivity_minutes: Mapped[int] = mapped_column(
        Integer, default=60, nullable=False
    )
    allow_external_ai: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    custom_stopwords_json: Mapped[List[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    preferred_date_order: Mapped[str] = mapped_column(
        String(16), default="auto", nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user = relationship("User", back_populates="settings")
