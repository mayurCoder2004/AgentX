from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.ai_investigation import (
    InvestigationFinding,
    InvestigationRecommendation,
)
from app.schemas.remediation import RemediationAction


class InvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    status: str
    root_cause: str | None = None
    confidence_score: int | None = None
    summary: str | None = None
    review_reason: str | None = None
    findings: list[InvestigationFinding] | None = None
    recommendations: list[InvestigationRecommendation] | None = None

    remediation_summary: str | None = None
    remediation_actions: list[RemediationAction] | None = None
    safety_notes: list[str] | None = None
    requires_human_approval: bool = True

    remediation_approval_status: str = "pending"
    remediation_approved_at: datetime | None = None
    remediation_rejection_reason: str | None = None

    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
