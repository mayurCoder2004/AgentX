import pytest
from unittest.mock import Mock

from app.workflows.investigation_workflow import InvestigationWorkflow


def test_workflow_runs_all_agents_in_order(monkeypatch):
    log_analysis_result = Mock(name="log_analysis_result")
    rca_result = Mock(name="rca_result")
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
        "app.workflows.investigation_workflow.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RemediationAgent",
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
        "app.workflows.investigation_workflow.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RemediationAgent",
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
        "app.workflows.investigation_workflow.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RemediationAgent",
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
            return Mock()

    class MockRemediationAgent:
        def generate_plan(self, **kwargs):
            raise RuntimeError("Remediation failed")

    monkeypatch.setattr(
        "app.workflows.investigation_workflow.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RCAAgent",
        MockRCAAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RemediationAgent",
        MockRemediationAgent,
    )

    workflow = InvestigationWorkflow()

    with pytest.raises(RuntimeError, match="Remediation failed"):
        workflow.run(
            incident_title="Test incident",
            incident_description=None,
            logs=[],
        )
