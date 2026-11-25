from pydantic import BaseModel, Field

from app.schemas.ai_investigation import (
    InvestigationFinding,
    InvestigationRecommendation,
)


class RCAResponse(BaseModel):
    root_cause: str = Field(
        description="The most likely underlying cause of the incident"
    )

    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence in the identified root cause, from 0 to 100"
    )

    summary: str = Field(
        description="A concise summary of the root cause analysis"
    )

    evidence: list[str] = Field(
        description="Specific incident or log evidence supporting the root cause"
    )

    findings: list[InvestigationFinding] = Field(
        description="Technical findings supported by specific evidence"
    )

    alternative_hypotheses: list[str] = Field(
        description="Other plausible explanations that cannot yet be ruled out"
    )

    missing_information: list[str] = Field(
        description="Additional information needed to confirm the root cause"
    )

    recommendations: list[InvestigationRecommendation] = Field(
        description="Safe recommended steps to investigate or address the incident"
    )
