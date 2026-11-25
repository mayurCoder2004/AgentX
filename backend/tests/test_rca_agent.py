from unittest.mock import Mock

import pytest

from app.agents.rca_agent import RCAAgent
from app.schemas.rca import RCAResponse


@pytest.fixture
def mock_gemini_service(monkeypatch):
    mock_service = Mock()

    monkeypatch.setattr(
        "app.agents.rca_agent.GeminiService",
        lambda: mock_service,
    )

    return mock_service


def test_rca_agent_returns_structured_analysis(mock_gemini_service):
    expected_response = RCAResponse(
        root_cause="Database connection pool exhausted",
        confidence_score=95,
        evidence=[
            "Connection pool exhausted",
            "Failed to acquire database connection",
        ],
        alternative_hypotheses=[
            "Long-running database queries",
        ],
        missing_information=[
            "Database connection utilization metrics",
        ],
    )

    mock_gemini_service.generate_structured_response.return_value = (
        expected_response
    )

    agent = RCAAgent()

    result = agent.analyze(
        incident_title="Payment API returning HTTP 500",
        incident_description="Customers cannot complete payments",
        logs=[
            {
                "level": "ERROR",
                "message": "Connection pool exhausted",
                "source": "database.py",
                "timestamp": "2026-11-25T10:30:00",
            }
        ],
    )

    assert result == expected_response
    assert result.confidence_score == 95

    mock_gemini_service.generate_structured_response.assert_called_once()

    call_args = (
        mock_gemini_service.generate_structured_response.call_args
    )

    assert "Payment API returning HTTP 500" in call_args.args[0]
    assert "Connection pool exhausted" in call_args.args[0]
    assert call_args.args[1] == RCAResponse


def test_rca_agent_handles_empty_response(mock_gemini_service):
    mock_gemini_service.generate_structured_response.side_effect = (
        RuntimeError("Gemini returned an empty or invalid RCA response")
    )

    agent = RCAAgent()

    with pytest.raises(RuntimeError, match="empty or invalid RCA response"):
        agent.analyze(
            incident_title="Test incident",
            incident_description=None,
            logs=[],
        )
