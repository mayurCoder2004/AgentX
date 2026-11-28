from typing import Literal

from pydantic import BaseModel, Field


class RemediationAction(BaseModel):
    title: str = Field(
        description="Short title of the proposed remediation action"
    )

    description: str = Field(
        description="Specific steps required to address the incident"
    )

    risk_level: Literal["low", "medium", "high", "critical"] = Field(
        description="Risk level of performing this action"
    )

    reason: str = Field(
        description="Why this action is recommended"
    )

    prerequisites: list[str] = Field(
        description="Checks or conditions required before execution"
    )

    rollback_plan: str = Field(
        description="How to safely undo this action if it fails"
    )

    approval_required: bool = Field(
        default=True,
        description="Whether human approval is required before execution"
    )


class RemediationResponse(BaseModel):
    summary: str = Field(
        description="Summary of the proposed remediation strategy"
    )

    actions: list[RemediationAction] = Field(
        description="Ordered list of proposed remediation actions"
    )

    requires_human_approval: bool = Field(
        default=True,
        description="Human approval is mandatory before any action executes"
    )

    safety_notes: list[str] = Field(
        description="Important safety considerations before remediation"
    )
