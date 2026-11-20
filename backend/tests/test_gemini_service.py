from unittest.mock import Mock

import pytest

from app.schemas.ai_investigation import (
    AIInvestigationResponse,
    InvestigationFinding,
    InvestigationRecommendation,
)
from app.services.gemini_service import GeminiService


@pytest.fixture
def mock_gemini_client(monkeypatch):
    mock_client = Mock()

    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    monkeypatch.setattr(
        "app.services.gemini_service.genai.Client",
        lambda **kwargs: mock_client,
    )

    return mock_client


def test_investigate_incident_returns_structured_response(
    mock_gemini_client,
):
    expected_response = AIInvestigationResponse(
        root_cause="Database connection pool exhausted",
        confidence_score=95,
        summary="The database pool reached its maximum capacity.",
        findings=[
            InvestigationFinding(
                finding="All database connections are occupied",
                evidence="Active connections: 100, Max connections: 100",
            ),
        ],
        recommendations=[
            InvestigationRecommendation(
                action="Inspect active database connections",
                reason="Identify connection leaks or long-running queries.",
            ),
        ],
    )

    mock_gemini_client.models.generate_content.return_value.parsed = (
        expected_response
    )

    service = GeminiService()

    result = service.investigate_incident(
        incident_title="Payment API returning HTTP 500",
        incident_description="Database connection problems",
        logs=[
            {
                "level": "ERROR",
                "message": "Connection pool exhausted",
                "source": "database.py",
                "timestamp": "2026-11-20T10:30:00",
            }
        ],
    )

    assert result == expected_response
    assert result.confidence_score == 95

    mock_gemini_client.models.generate_content.assert_called_once()


def test_investigate_incident_raises_when_response_is_empty(
    mock_gemini_client,
):
    mock_gemini_client.models.generate_content.return_value.parsed = None

    service = GeminiService()

    with pytest.raises(
        RuntimeError,
        match="empty or invalid investigation response",
    ):
        service.investigate_incident(
            incident_title="Test incident",
            incident_description=None,
            logs=[],
        )


def test_gemini_service_requires_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(
        RuntimeError,
        match="GEMINI_API_KEY is missing",
    ):
        GeminiService()
