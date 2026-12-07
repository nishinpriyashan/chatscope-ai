from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class ParserReportSchema(BaseModel):
    """Diagnostics and confidence details produced by the WhatsApp parser."""

    encoding: str
    bom_detected: bool
    detected_format: str
    date_order: str
    date_order_ambiguous: bool
    uses_12h_clock: bool
    confidence: float
    requires_confirmation: bool
    matched_header_lines: int
    total_non_empty_lines: int
    system_message_count: int
    media_message_count: int
    warnings: List[str]


class NormalizedMessageSchema(BaseModel):
    """Canonical normalized message record matching Section 5 specification."""

    id: str
    conversation_id: str
    participant: Optional[str] = None
    timestamp: Optional[str] = None
    message: str
    message_type: str
    is_system_message: bool
    word_count: int
    character_count: int


class ParticipantSummarySchema(BaseModel):
    """Participant record summary."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    display_name: str
    total_messages: int
    total_words: int


class ConversationSummarySchema(BaseModel):
    """Summary metadata for a stored WhatsApp conversation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    original_filename: str
    encoding: Optional[str] = None
    detected_format: Optional[str] = None
    parser_confidence: Optional[float] = None
    uploaded_at: datetime
    first_message_at: Optional[datetime] = None
    last_message_at: Optional[datetime] = None
    total_messages: int
    participant_count: int = 0
    processing_status: str


class ConversationUploadResponse(BaseModel):
    """Response from uploading or previewing a WhatsApp TXT export."""

    status: str  # "saved" | "confirmation_required" | "preview"
    conversation: Optional[ConversationSummarySchema] = None
    parser_report: ParserReportSchema
    participants_preview: List[ParticipantSummarySchema]
    preview_messages: List[NormalizedMessageSchema]


class ConversationListResponse(BaseModel):
    """Paginated list of user conversations."""

    items: List[ConversationSummarySchema]
    total: int
    page: int
    page_size: int


class ConversationDetailResponse(BaseModel):
    """Detailed view of a parsed conversation with participants and paginated messages."""

    conversation: ConversationSummarySchema
    participants: List[ParticipantSummarySchema]
    messages: List[NormalizedMessageSchema]
    total_messages: int
    page: int
    page_size: int


class DeleteConversationResponse(BaseModel):
    """Confirmation of permanent conversation deletion."""

    deleted: bool
    conversation_id: str
