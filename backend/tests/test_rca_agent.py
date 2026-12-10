from unittest.mock import Mock

import pytest

from app.agents.rca_agent import RCAAgent
from app.schemas.ai_investigation import (
    InvestigationFinding,
    InvestigationRecommendation,
)
from app.schemas.log_analysis import (
    LogAnalysisResponse,
    LogPattern,
    LogAnomaly,
)
from app.schemas.rca import RCAResponse


@pytest.fixture
def mock_gemini_service(monkeypatch):
    mock_service = Mock()

    monkeypatch.setattr(
        "app.agents.rca_agent.GeminiService",
        lambda: mock_service,
    )

    return mock_service


@pytest.fixture
def expected_rca_response():
    return RCAResponse(
        root_cause="Database connection pool exhausted",
        confidence_score=95,
        summary="The payment service cannot acquire database connections.",
        evidence=[
            "Connection pool exhausted",
            "Failed to acquire database connection",
        ],
        findings=[
            InvestigationFinding(
                finding="Connection pool is exhausted",
                evidence="Connection pool exhausted log entry",
            ),
        ],
        alternative_hypotheses=["Long-running database queries"],
        missing_information=["Database connection utilization metrics"],
        recommendations=[
            InvestigationRecommendation(
                action="Inspect active database connections",
                reason="Identify possible connection leaks.",
            ),
        ],
    )


@pytest.fixture
def sample_log_analysis():
    return LogAnalysisResponse(
        summary="Repeated database connection failures detected.",
        patterns=[
            LogPattern(
                pattern="Repeated connection failures",
                evidence=["Connection pool exhausted"],
            )
        ],
        anomalies=[
            LogAnomaly(
                description="Database connection pool exhaustion",
                severity="high",
                evidence=["Connection pool exhausted"],
            )
        ],
        timeline=[],
        evidence=["Connection pool exhausted"],
        missing_information=["Database connection utilization metrics"],
    )


def test_rca_agent_returns_structured_analysis(
    mock_gemini_service,
    expected_rca_response,
):
    mock_gemini_service.generate_structured_response.return_value = (
        expected_rca_response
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

    assert result == expected_rca_response
    assert result.confidence_score == 95

    call_args = mock_gemini_service.generate_structured_response.call_args

    assert "Payment API returning HTTP 500" in call_args.args[0]
    assert "Connection pool exhausted" in call_args.args[0]
    assert "No separate log analysis report provided." in call_args.args[0]
    assert call_args.args[1] == RCAResponse


def test_rca_agent_uses_log_analysis_report(
    mock_gemini_service,
    expected_rca_response,
    sample_log_analysis,
):
    mock_gemini_service.generate_structured_response.return_value = (
        expected_rca_response
    )

    agent = RCAAgent()

    result = agent.analyze(
        incident_title="Payment API failure",
        incident_description="Payments are failing",
        logs=[
            {
                "level": "ERROR",
                "message": "Connection pool exhausted",
                "source": "database.py",
                "timestamp": "2026-11-27T10:00:00",
            }
        ],
        log_analysis=sample_log_analysis,
    )

    assert result == expected_rca_response

    prompt = (
        mock_gemini_service.generate_structured_response.call_args.args[0]
    )

    assert "Repeated database connection failures detected." in prompt
    assert "Repeated connection failures" in prompt
    assert "The original raw logs are the primary evidence." in prompt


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

def test_rca_agent_uses_historical_investigation_context(
    mock_gemini_service,
    expected_rca_response,
):
    mock_gemini_service.generate_structured_response.return_value = (
        expected_rca_response
    )

    historical_context = [
        {
            "incident_title": "Previous database failure",
            "incident_description": "Payment service experienced connection failures.",
            "incident_severity": "high",
            "root_cause": "Database connection pool exhausted",
            "summary": "Previous investigation identified connection exhaustion.",
            "confidence_score": 92,
            "findings": [
                {"finding": "Connection pool reached its limit"}
            ],
            "recommendations": [
                {"action": "Inspect database connection utilization"}
            ],
        }
    ]

    agent = RCAAgent()

    result = agent.analyze(
        incident_title="Current payment API failure",
        incident_description="Payment requests are failing again.",
        logs=[
            {
                "level": "ERROR",
                "message": "Database connection timeout",
                "source": "database.py",
                "timestamp": "2026-12-10T10:00:00",
            }
        ],
        historical_context=historical_context,
    )

    assert result == expected_rca_response

    prompt = (
        mock_gemini_service.generate_structured_response.call_args.args[0]
    )

    assert "Previous database failure" in prompt
    assert "Database connection pool exhausted" in prompt
    assert "92" in prompt
    assert "Historical investigations are references, not proof" in prompt
    assert "If historical findings conflict with current evidence" in prompt
    assert "The original raw logs are the primary evidence." in prompt
