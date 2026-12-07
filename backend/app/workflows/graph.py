from langgraph.graph import END, START, StateGraph

from app.workflows.state import InvestigationState
from app.workflows.nodes import (
    log_analysis_node,
    rca_node,
    remediation_node,
)


def build_investigation_graph():
    graph = StateGraph(InvestigationState)

    # Register workflow nodes
    graph.add_node("log_analysis", log_analysis_node)
    graph.add_node("rca", rca_node)
    graph.add_node("remediation", remediation_node)

    # Define execution order
    graph.add_edge(START, "log_analysis")
    graph.add_edge("log_analysis", "rca")
    graph.add_edge("rca", "remediation")
    graph.add_edge("remediation", END)

    return graph.compile()
