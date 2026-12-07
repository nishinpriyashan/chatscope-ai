import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy import DateTime, ForeignKey, Index, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AnalyticsResult(Base):
    """Persisted JSON analytics payload per conversation and analytics module type."""

    __tablename__ = "analytics"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    conversation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    analytics_type: Mapped[str] = mapped_column(String(64), nullable=False)
    result_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    conversation = relationship("Conversation", back_populates="analytics_results")

    __table_args__ = (
        UniqueConstraint("conversation_id", "analytics_type", name="uq_analytics_conv_type"),
        Index("ix_analytics_conv_type", "conversation_id", "analytics_type"),
    )
