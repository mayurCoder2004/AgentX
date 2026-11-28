import pytest
from unittest.mock import MagicMock

from app.agents.remediation_agent import RemediationAgent
from app.schemas.rca import RCAResponse
from app.schemas.remediation import (
    RemediationAction,
    RemediationResponse,
)


@pytest.fixture
def mock_gemini_service(monkeypatch):
    mock_service = MagicMock()

    monkeypatch.setattr(
        "app.agents.remediation_agent.GeminiService",
        lambda: mock_service,
    )

    return mock_service


@pytest.fixture
def sample_rca():
    return RCAResponse(
        root_cause="Database connection pool exhaustion",
        confidence_score=95,
        summary="Payment service cannot acquire database connections.",
        evidence=["Connection pool exhausted"],
        findings=[],
        alternative_hypotheses=[],
        missing_information=["Database utilization metrics"],
        recommendations=[],
    )


@pytest.fixture
def sample_remediation():
    return RemediationResponse(
        summary="Investigate database connection utilization first.",
        actions=[
            RemediationAction(
                title="Inspect active database connections",
                description="Review active, idle, and long-running connections.",
                risk_level="low",
                reason="Identify connection usage before changing configuration.",
                prerequisites=["Database monitoring access"],
                rollback_plan="No changes are made during inspection.",
                approval_required=True,
            )
        ],
        requires_human_approval=True,
        safety_notes=["Do not modify pool settings without approval."],
    )


def test_remediation_agent_returns_structured_plan(
    mock_gemini_service,
    sample_rca,
    sample_remediation,
):
    mock_gemini_service.generate_structured_response.return_value = (
        sample_remediation
    )

    agent = RemediationAgent()
    result = agent.generate_plan(sample_rca)

    assert result == sample_remediation
    assert result.requires_human_approval is True
    assert result.actions[0].approval_required is True

    call_args = (
        mock_gemini_service.generate_structured_response.call_args
    )

    assert "Database connection pool exhaustion" in call_args.args[0]
    assert call_args.args[1] == RemediationResponse


def test_remediation_agent_requires_human_approval(
    mock_gemini_service,
    sample_rca,
    sample_remediation,
):
    mock_gemini_service.generate_structured_response.return_value = (
        sample_remediation
    )

    agent = RemediationAgent()
    result = agent.generate_plan(sample_rca)

    assert result.requires_human_approval is True

    for action in result.actions:
        assert action.approval_required is True


def test_remediation_agent_propagates_gemini_failure(
    mock_gemini_service,
    sample_rca,
):
    mock_gemini_service.generate_structured_response.side_effect = (
        RuntimeError("Gemini API unavailable")
    )

    agent = RemediationAgent()

    with pytest.raises(RuntimeError, match="Gemini API unavailable"):
        agent.generate_plan(sample_rca)


def test_remediation_agent_overrides_disabled_approval(
    mock_gemini_service,
    sample_rca,
    sample_remediation,
):
    # Simulate Gemini returning an unsafe response.
    sample_remediation.requires_human_approval = False
    sample_remediation.actions[0].approval_required = False

    mock_gemini_service.generate_structured_response.return_value = (
        sample_remediation
    )

    agent = RemediationAgent()
    result = agent.generate_plan(sample_rca)

    # Backend must enforce approval regardless of Gemini's response.
    assert result.requires_human_approval is True
    assert result.actions[0].approval_required is True
