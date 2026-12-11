from collections.abc import AsyncIterator
from typing import Any

from app.workflows.graph import build_investigation_graph


class InvestigationWorkflow:
    def __init__(self):
        self.graph = build_investigation_graph()

    def _build_initial_state(
        self,
        incident_title: str,
        incident_description: str | None,
        logs: list[dict],
        historical_context: list[dict] | None = None,
    ) -> dict:
        return {
            "incident_title": incident_title,
            "incident_description": incident_description,
            "logs": logs,
            "historical_context": historical_context or [],
        }

    def run(
        self,
        incident_title: str,
        incident_description: str | None,
        logs: list[dict],
        historical_context: list[dict] | None = None,
    ) -> dict:
        initial_state = self._build_initial_state(
            incident_title=incident_title,
            incident_description=incident_description,
            logs=logs,
            historical_context=historical_context,
        )

        result = self.graph.invoke(initial_state)

        return {
            "log_analysis": result["log_analysis"],
            "rca": result["rca"],
            "remediation": result.get("remediation"),
            "routing_decision": result["routing_decision"],
            "review_reason": result.get("review_reason"),
        }

    async def stream(
        self,
        incident_title: str,
        incident_description: str | None,
        logs: list[dict],
        historical_context: list[dict] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        initial_state = self._build_initial_state(
            incident_title=incident_title,
            incident_description=incident_description,
            logs=logs,
            historical_context=historical_context,
        )

        async for update in self.graph.astream(
            initial_state,
            stream_mode="updates",
        ):
            yield update
