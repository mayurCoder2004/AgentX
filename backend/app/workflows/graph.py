from langgraph.graph import END, START, StateGraph

from app.workflows.state import InvestigationState
from app.workflows.nodes import (
    log_analysis_node,
    rca_node,
    remediation_node,
    remediation_routing_node,
    route_after_rca,
)


def human_review_node(state: InvestigationState) -> dict:
    rca_result = state["rca"]

    reasons = []

    if rca_result.confidence_score < 70:
        reasons.append(
            f"RCA confidence is below the required threshold: "
            f"{rca_result.confidence_score}%"
        )

    if rca_result.missing_information:
        reasons.append(
            "Additional information is required: "
            + "; ".join(rca_result.missing_information)
        )

    return {
        "routing_decision": "human_review",
        "review_reason": " ".join(reasons),
    }


def build_investigation_graph():
    graph = StateGraph(InvestigationState)

    # Register workflow nodes
    graph.add_node("log_analysis", log_analysis_node)
    graph.add_node("rca", rca_node)
    graph.add_node("remediation", remediation_node)
    graph.add_node("remediation_routing", remediation_routing_node)
    graph.add_node("human_review", human_review_node)

    # Define initial execution order
    graph.add_edge(START, "log_analysis")
    graph.add_edge("log_analysis", "rca")

    # Choose the next node based on RCA results
    graph.add_conditional_edges(
        "rca",
        route_after_rca,
        {
            "generate_remediation": "remediation_routing",
            "human_review": "human_review",
        },
    )

    # Both paths terminate the workflow
    graph.add_edge("remediation_routing", "remediation")
    graph.add_edge("remediation", END)
    graph.add_edge("human_review", END)

    return graph.compile()
