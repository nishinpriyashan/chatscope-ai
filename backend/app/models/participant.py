import uuid

from sqlalchemy import ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Participant(Base):
    """Unique participant extracted from a WhatsApp conversation."""

    __tablename__ = "participants"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    conversation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    total_messages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_words: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    conversation = relationship("Conversation", back_populates="participants")
    messages = relationship("Message", back_populates="participant")

    __table_args__ = (
        UniqueConstraint("conversation_id", "display_name", name="uq_participant_conv_name"),
        Index("ix_participants_conv_messages", "conversation_id", "total_messages"),
    )
