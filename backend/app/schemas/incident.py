from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None

    severity: str = Field(
        default="medium",
        pattern="^(low|medium|high|critical)$"
    )


class IncidentResponse(BaseModel):
    id: int
    application_id: int
    title: str
    description: str | None
    severity: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class IncidentStatusUpdate(BaseModel):
    status: str = Field(
        pattern="^(open|investigating|resolved|closed)$"
    )
