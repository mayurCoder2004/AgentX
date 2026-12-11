import pytest
from unittest.mock import Mock

from app.workflows.investigation_workflow import InvestigationWorkflow


def test_workflow_runs_all_agents_in_order(monkeypatch):
    log_analysis_result = Mock(name="log_analysis_result")
    rca_result = Mock(name="rca_result")
    rca_result.confidence_score = 90
    rca_result.missing_information = []
    remediation_result = Mock(name="remediation_result")

    execution_order = []

    class MockLogAnalysisAgent:
        def analyze(self, logs):
            execution_order.append("log_analysis")
            return log_analysis_result

    class MockRCAAgent:
        def analyze(self, **kwargs):
            execution_order.append("rca")
            assert kwargs["log_analysis"] is log_analysis_result
            return rca_result

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            execution_order.append("remediation")
            assert kwargs["rca_result"] is rca_result
            return remediation_result

    monkeypatch.setattr(
        "app.workflows.nodes.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RemediationAgent",
        MockRemediationAgent,
    )

    workflow = InvestigationWorkflow()

    result = workflow.run(
        incident_title="Payment API failure",
        incident_description="Payments are failing",
        logs=[{"level": "ERROR", "message": "Database failure"}],
    )

    assert execution_order == [
        "log_analysis",
        "rca",
        "remediation",
    ]
    assert result["log_analysis"] is log_analysis_result
    assert result["rca"] is rca_result
    assert result["remediation"] is remediation_result


def test_workflow_stops_when_log_analysis_fails(monkeypatch):
    class MockLogAnalysisAgent:
        def analyze(self, logs):
            raise RuntimeError("Log analysis failed")

    class MockRCAAgent:
        def analyze(self, **kwargs):
            raise AssertionError("RCA should not run")

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            raise AssertionError("Remediation should not run")

    monkeypatch.setattr(
        "app.workflows.nodes.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RemediationAgent",
        MockRemediationAgent,
    )

    workflow = InvestigationWorkflow()

    with pytest.raises(RuntimeError, match="Log analysis failed"):
        workflow.run(
            incident_title="Test incident",
            incident_description=None,
            logs=[],
        )


def test_workflow_stops_when_rca_fails(monkeypatch):
    class MockLogAnalysisAgent:
        def analyze(self, logs):
            return Mock()

    class MockRCAAgent:
        def analyze(self, **kwargs):
            raise RuntimeError("RCA failed")

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            raise AssertionError("Remediation should not run")

    monkeypatch.setattr(
        "app.workflows.nodes.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RemediationAgent",
        MockRemediationAgent,
    )

    workflow = InvestigationWorkflow()

    with pytest.raises(RuntimeError, match="RCA failed"):
        workflow.run(
            incident_title="Test incident",
            incident_description=None,
            logs=[],
        )


def test_workflow_stops_when_remediation_fails(monkeypatch):
    class MockLogAnalysisAgent:
        def analyze(self, logs):
            return Mock()

    class MockRCAAgent:
        def analyze(self, **kwargs):
            result = Mock()
            result.confidence_score = 90
            result.missing_information = []
            return result

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            raise RuntimeError("Remediation failed")

    monkeypatch.setattr(
        "app.workflows.nodes.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RemediationAgent",
        MockRemediationAgent,
    )

    workflow = InvestigationWorkflow()

    with pytest.raises(RuntimeError, match="Remediation failed"):
        workflow.run(
            incident_title="Test incident",
            incident_description=None,
            logs=[],
        )



def test_workflow_routes_to_human_review_when_confidence_is_low(monkeypatch):
    rca_result = Mock()
    rca_result.confidence_score = 65
    rca_result.missing_information = ["Database metrics"]

    execution_order = []

    class MockLogAnalysisAgent:
        def analyze(self, logs):
            execution_order.append("log_analysis")
            return Mock()

    class MockRCAAgent:
        def analyze(self, **kwargs):
            execution_order.append("rca")
            return rca_result

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            execution_order.append("remediation")
            raise AssertionError("Remediation must not run")

    monkeypatch.setattr(
        "app.workflows.nodes.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RemediationAgent",
        MockRemediationAgent,
    )

    workflow = InvestigationWorkflow()

    result = workflow.run(
        incident_title="Payment API failure",
        incident_description="Payments are failing",
        logs=[{"level": "ERROR", "message": "Database timeout"}],
    )

    assert execution_order == ["log_analysis", "rca"]
    assert result["remediation"] is None
    assert result["routing_decision"] == "human_review"
    assert "65%" in result["review_reason"]
    assert "Database metrics" in result["review_reason"]


def test_workflow_routes_to_remediation_when_confidence_is_high(monkeypatch):
    rca_result = Mock()
    rca_result.confidence_score = 90
    rca_result.missing_information = []

    remediation_result = Mock(name="remediation_result")
    execution_order = []

    class MockLogAnalysisAgent:
        def analyze(self, logs):
            execution_order.append("log_analysis")
            return Mock()

    class MockRCAAgent:
        def analyze(self, **kwargs):
            execution_order.append("rca")
            return rca_result

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            execution_order.append("remediation")
            assert kwargs["rca_result"] is rca_result
            return remediation_result

    monkeypatch.setattr(
        "app.workflows.nodes.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RemediationAgent",
        MockRemediationAgent,
    )

    workflow = InvestigationWorkflow()

    result = workflow.run(
        incident_title="Payment API failure",
        incident_description="Payments are failing",
        logs=[{"level": "ERROR", "message": "Database timeout"}],
    )

    assert execution_order == [
        "log_analysis",
        "rca",
        "remediation",
    ]
    assert result["remediation"] is remediation_result
    assert result["routing_decision"] == "generate_remediation"
    assert result["review_reason"] is None


@pytest.mark.parametrize(
    "confidence, missing_information, expected_route",
    [
        (69, [], "human_review"),
        (70, [], "generate_remediation"),
        (70, ["Database metrics"], "human_review"),
    ],
)
def test_route_after_rca_boundary_conditions(
    confidence,
    missing_information,
    expected_route,
):
    from app.workflows.nodes import route_after_rca

    rca_result = Mock()
    rca_result.confidence_score = confidence
    rca_result.missing_information = missing_information

    result = route_after_rca({"rca": rca_result})

    assert result == expected_route

def test_workflow_stream_emits_node_updates(monkeypatch):
    import asyncio

    class MockLogAnalysisAgent:
        def analyze(self, logs):
            return Mock(name="log_analysis_result")

    class MockRCAAgent:
        def analyze(self, **kwargs):
            result = Mock(name="rca_result")
            result.confidence_score = 90
            result.missing_information = []
            return result

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            return Mock(name="remediation_result")

    monkeypatch.setattr(
        "app.workflows.nodes.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.nodes.RemediationAgent",
        MockRemediationAgent,
    )

    async def collect_updates():
        workflow = InvestigationWorkflow()
        updates = []

        async for update in workflow.stream(
            incident_title="Test incident",
            incident_description="Testing workflow streaming",
            logs=[{"level": "ERROR", "message": "Database timeout"}],
        ):
            updates.extend(update.keys())

        return updates

    updates = asyncio.run(collect_updates())

    assert updates == [
        "log_analysis",
        "rca",
        "remediation_routing",
        "remediation",
    ]
