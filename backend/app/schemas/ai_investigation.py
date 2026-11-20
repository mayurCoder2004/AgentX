from pydantic import BaseModel, Field


class InvestigationFinding(BaseModel):
    finding: str = Field(
        description="A technical finding discovered during investigation"
    )

    evidence: str = Field(
        description="Specific log or incident evidence supporting this finding"
    )


class InvestigationRecommendation(BaseModel):
    action: str = Field(
        description="A recommended action to address the incident"
    )

    reason: str = Field(
        description="Why this action may help resolve the incident"
    )


class AIInvestigationResponse(BaseModel):
    root_cause: str = Field(
        description="The most likely root cause of the incident"
    )

    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence in the root cause, from 0 to 100"
    )

    summary: str = Field(
        description="A concise summary of the investigation"
    )

    findings: list[InvestigationFinding] = Field(
        description="Evidence-backed technical findings"
    )

    recommendations: list[InvestigationRecommendation] = Field(
        description="Recommended steps to resolve or investigate further"
    )
