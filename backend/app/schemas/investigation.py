from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.ai_investigation import (
    InvestigationFinding,
    InvestigationRecommendation,
)


class InvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    status: str
    root_cause: str | None = None
    confidence_score: int | None = None
    summary: str | None = None
    findings: list[InvestigationFinding] | None = None
    recommendations: list[InvestigationRecommendation] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
