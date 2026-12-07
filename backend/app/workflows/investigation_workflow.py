from app.workflows.graph import build_investigation_graph


class InvestigationWorkflow:
    def __init__(self):
        self.graph = build_investigation_graph()

    def run(
        self,
        incident_title: str,
        incident_description: str | None,
        logs: list[dict],
    ) -> dict:

        # Prepare the initial state for LangGraph
        initial_state = {
            "incident_title": incident_title,
            "incident_description": incident_description,
            "logs": logs,
        }

        # Execute the complete investigation graph
        result = self.graph.invoke(initial_state)

        # Preserve the existing workflow response structure
        return {
            "log_analysis": result["log_analysis"],
            "rca": result["rca"],
            "remediation": result["remediation"],
        }
