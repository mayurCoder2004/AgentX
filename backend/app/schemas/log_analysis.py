from pydantic import BaseModel, Field


class LogPattern(BaseModel):
    pattern: str = Field(
        description="Description of a recurring log pattern"
    )
    evidence: list[str] = Field(
        description="Actual log messages supporting this pattern"
    )


class LogAnomaly(BaseModel):
    description: str = Field(
        description="Description of an unusual log event"
    )
    severity: str = Field(
        description="Observed severity: low, medium, high, or critical"
    )
    evidence: list[str] = Field(
        description="Actual log messages supporting this anomaly"
    )


class LogTimelineEvent(BaseModel):
    timestamp: str = Field(
        description="Timestamp of the event as provided in the logs"
    )
    level: str = Field(
        description="Log severity level"
    )
    source: str = Field(
        description="Origin of the log event"
    )
    event: str = Field(
        description="Description of the event based on the log message"
    )


class LogAnalysisResponse(BaseModel):
    summary: str = Field(
        description="Overall summary of the incident logs"
    )
    patterns: list[LogPattern] = Field(
        description="Recurring patterns identified in the logs"
    )
    anomalies: list[LogAnomaly] = Field(
        description="Unusual events identified in the logs"
    )
    timeline: list[LogTimelineEvent] = Field(
        description="Important events in chronological order"
    )
    evidence: list[str] = Field(
        description="Important raw log messages supporting the analysis"
    )
    missing_information: list[str] = Field(
        description="Additional information needed for better analysis"
    )
