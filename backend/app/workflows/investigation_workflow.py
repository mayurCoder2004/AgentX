from app.workflows.graph import build_investigation_graph


class InvestigationWorkflow:
    def __init__(self):
        self.graph = build_investigation_graph()

    def run(
        self,
        incident_title: str,
        incident_description: str | None,
        logs: list[dict],
        historical_context: list[dict] | None = None,
    ) -> dict:
        initial_state = {
            "incident_title": incident_title,
            "incident_description": incident_description,
            "logs": logs,
            "historical_context": historical_context or [],
        }

        result = self.graph.invoke(initial_state)

        return {
            "log_analysis": result["log_analysis"],
            "rca": result["rca"],
            "remediation": result.get("remediation"),
            "routing_decision": result["routing_decision"],
            "review_reason": result.get("review_reason"),
        }
