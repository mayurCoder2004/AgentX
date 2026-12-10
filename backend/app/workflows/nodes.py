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
        historical_context=state.get("historical_context", []),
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


def route_after_rca(state: InvestigationState) -> str:
    rca_result = state["rca"]

    if (
        rca_result.confidence_score >= 70
        and not rca_result.missing_information
    ):
        return "generate_remediation"

    return "human_review"


def remediation_routing_node(state: InvestigationState) -> dict:
    return {
        "routing_decision": "generate_remediation",
        "review_reason": None,
    }
