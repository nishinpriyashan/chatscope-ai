from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class GenerateReportRequest(BaseModel):
    """Payload to generate a downloadable PDF, CSV, or XLSX report."""

    report_type: Literal["pdf", "csv", "xlsx"] = "pdf"
    sections: Optional[List[str]] = None
    inactivity_minutes: int = Field(default=60, ge=1, le=10080)


class ReportSummarySchema(BaseModel):
    """Metadata for a generated downloadable report."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    report_type: str
    generated_at: datetime


class ReportListResponse(BaseModel):
    """List of reports generated for a conversation."""

    conversation_id: str
    items: List[ReportSummarySchema]
