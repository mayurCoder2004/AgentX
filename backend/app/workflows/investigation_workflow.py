from app.agents.log_analysis_agent import LogAnalysisAgent
from app.agents.rca_agent import RCAAgent


class InvestigationWorkflow:
    def __init__(self):
        self.log_analysis_agent = LogAnalysisAgent()
        self.rca_agent = RCAAgent()

    def run(
        self,
        incident_title: str,
        incident_description: str | None,
        logs: list[dict],
    ) -> dict:

        # Step 1: Analyze the raw incident logs
        log_analysis = self.log_analysis_agent.analyze(logs)

        # Step 2: Identify the root cause using the logs
        # and the structured log analysis report
        rca_result = self.rca_agent.analyze(
            incident_title=incident_title,
            incident_description=incident_description,
            logs=logs,
            log_analysis=log_analysis,
        )

        # Step 3: Return both agent results
        return {
            "log_analysis": log_analysis,
            "rca": rca_result,
        }

