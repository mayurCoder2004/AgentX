from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    environment: str = Field(
        default="development",
        max_length=50
    )


class ApplicationUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=255
    )
    description: str | None = None
    environment: str | None = Field(
        default=None,
        max_length=50
    )


class ApplicationResponse(BaseModel):
    id: int
    name: str
    description: str | None
    environment: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
