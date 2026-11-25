from pydantic import BaseModel, Field


class RCAResponse(BaseModel):
    root_cause: str = Field(
        description="The most likely underlying cause of the incident"
    )

    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence in the identified root cause, from 0 to 100"
    )

    evidence: list[str] = Field(
        description="Specific incident or log evidence supporting the root cause"
    )

    alternative_hypotheses: list[str] = Field(
        description="Other plausible explanations that cannot yet be ruled out"
    )

    missing_information: list[str] = Field(
        description="Additional information needed to confirm the root cause"
    )