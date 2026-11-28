from app.agents.log_analysis_agent import LogAnalysisAgent
from app.agents.rca_agent import RCAAgent
from app.agents.remediation_agent import RemediationAgent


class InvestigationWorkflow:
    def __init__(self):
        self.log_analysis_agent = LogAnalysisAgent()
        self.rca_agent = RCAAgent()
        self.remediation_agent = RemediationAgent()

    def run(
        self,
        incident_title: str,
        incident_description: str | None,
        logs: list[dict],
    ) -> dict:

        # Step 1: Analyze the raw incident logs
        log_analysis = self.log_analysis_agent.analyze(logs)

        # Step 2: Identify the root cause
        rca_result = self.rca_agent.analyze(
            incident_title=incident_title,
            incident_description=incident_description,
            logs=logs,
            log_analysis=log_analysis,
        )

        # Step 3: Generate a remediation plan
        remediation_result = self.remediation_agent.generate_plan(
            rca_result=rca_result,
        )

        # Step 4: Return all agent results
        return {
            "log_analysis": log_analysis,
            "rca": rca_result,
            "remediation": remediation_result,
        }
