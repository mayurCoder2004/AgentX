from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LogEntryCreate(BaseModel):
    level: str = Field(
        default="INFO",
        pattern="^(DEBUG|INFO|WARNING|WARN|ERROR|CRITICAL)$"
    )

    message: str = Field(min_length=1)
    source: str | None = Field(default=None, max_length=255)
    timestamp: datetime | None = None


class LogEntryResponse(BaseModel):
    id: int
    incident_id: int
    level: str
    message: str
    source: str | None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
