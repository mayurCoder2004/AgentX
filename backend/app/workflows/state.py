from typing import Any, NotRequired, TypedDict


class InvestigationState(TypedDict):
    incident_title: str
    incident_description: str | None
    logs: list[dict[str, Any]]

    log_analysis: NotRequired[Any]
    rca: NotRequired[Any]
    remediation: NotRequired[Any]
