from unittest.mock import Mock, call

from app.workflows.investigation_workflow import InvestigationWorkflow


def test_workflow_runs_both_agents_in_order(monkeypatch):
    log_analysis_result = Mock(name="log_analysis_result")
    rca_result = Mock(name="rca_result")

    execution_order = []

    class MockLogAnalysisAgent:
        def analyze(self, logs):
            execution_order.append("log_analysis")
            assert logs == [{"level": "ERROR", "message": "Database failure"}]
            return log_analysis_result

    class MockRCAAgent:
        def analyze(self, **kwargs):
            execution_order.append("rca")
            assert kwargs["log_analysis"] is log_analysis_result
            assert kwargs["incident_title"] == "Payment API failure"
            return rca_result

    monkeypatch.setattr(
        "app.workflows.investigation_workflow.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RCAAgent",
        MockRCAAgent,
    )

    workflow = InvestigationWorkflow()

    result = workflow.run(
        incident_title="Payment API failure",
        incident_description="Payments are failing",
        logs=[{"level": "ERROR", "message": "Database failure"}],
    )

    assert execution_order == ["log_analysis", "rca"]
    assert result["log_analysis"] is log_analysis_result
    assert result["rca"] is rca_result


def test_workflow_does_not_run_rca_when_log_analysis_fails(monkeypatch):
    class MockLogAnalysisAgent:
        def analyze(self, logs):
            raise RuntimeError("Log analysis failed")

    class MockRCAAgent:
        def analyze(self, **kwargs):
            raise AssertionError("RCA should not run")

    monkeypatch.setattr(
        "app.workflows.investigation_workflow.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RCAAgent",
        MockRCAAgent,
    )

    workflow = InvestigationWorkflow()

    import pytest

    with pytest.raises(RuntimeError, match="Log analysis failed"):
        workflow.run(
            incident_title="Test incident",
            incident_description=None,
            logs=[],
        )


def test_workflow_passes_original_logs_to_rca(monkeypatch):
    original_logs = [
        {"level": "ERROR", "message": "Database failure"}
    ]
    log_analysis_result = Mock()
    captured = {}

    class MockLogAnalysisAgent:
        def analyze(self, logs):
            return log_analysis_result

    class MockRCAAgent:
        def analyze(self, **kwargs):
            captured.update(kwargs)
            return Mock()

    monkeypatch.setattr(
        "app.workflows.investigation_workflow.LogAnalysisAgent",
        MockLogAnalysisAgent,
    )
    monkeypatch.setattr(
        "app.workflows.investigation_workflow.RCAAgent",
        MockRCAAgent,
    )

    workflow = InvestigationWorkflow()

    workflow.run(
        incident_title="Test incident",
        incident_description=None,
        logs=original_logs,
    )

    assert captured["logs"] is original_logs
    assert captured["log_analysis"] is log_analysis_result
