from app.workflows.state import InvestigationState
from app.agents.log_analysis_agent import LogAnalysisAgent
from app.agents.rca_agent import RCAAgent
from app.agents.remediation_agent import RemediationAgent


def log_analysis_node(state: InvestigationState) -> dict:
    agent = LogAnalysisAgent()

    result = agent.analyze(
        logs=state["logs"],
    )

    return {
        "log_analysis": result,
    }

def rca_node(state: InvestigationState) -> dict:
    agent = RCAAgent()

    result = agent.analyze(
        incident_title=state["incident_title"],
        incident_description=state["incident_description"],
        logs=state["logs"],
        log_analysis=state["log_analysis"],
    )

    return {
        "rca": result,
    }

def remediation_node(state: InvestigationState) -> dict:
    agent = RemediationAgent()

    result = agent.generate_plan(
        rca_result=state["rca"],
    )

    return {
        "remediation": result,
    }
