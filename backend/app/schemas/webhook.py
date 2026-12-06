from typing import Literal

from pydantic import BaseModel, Field


class AlertWebhookPayload(BaseModel):
    source: str = Field(min_length=1, max_length=50)

    application_name: str = Field(min_length=1, max_length=255)
    environment: str = Field(min_length=1, max_length=50)

    alert_name: str = Field(min_length=1, max_length=255)
    description: str | None = None

    severity: Literal["low", "medium", "high", "critical"]

    status: Literal["firing", "resolved"]

    fingerprint: str = Field(min_length=1, max_length=255)

    labels: dict[str, str] = Field(default_factory=dict)
    annotations: dict[str, str] = Field(default_factory=dict)
