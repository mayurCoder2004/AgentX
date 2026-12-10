from typing import Any, Literal, NotRequired, TypedDict


class InvestigationState(TypedDict):
    incident_title: str
    incident_description: str | None
    logs: list[dict[str, Any]]
    historical_context: NotRequired[list[dict[str, Any]]]

    log_analysis: NotRequired[Any]
    rca: NotRequired[Any]
    remediation: NotRequired[Any]

    routing_decision: NotRequired[
        Literal["generate_remediation", "human_review"]
    ]
    review_reason: NotRequired[str | None]
