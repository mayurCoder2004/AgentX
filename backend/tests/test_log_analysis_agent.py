import pytest

from app.agents.log_analysis_agent import LogAnalysisAgent
from app.schemas.log_analysis import (
    LogAnalysisResponse,
    LogAnomaly,
    LogPattern,
    LogTimelineEvent,
)


@pytest.fixture
def mock_analysis(monkeypatch):
    mock_result = LogAnalysisResponse(
        summary="Database connection failures detected.",
        patterns=[
            LogPattern(
                pattern="Repeated database connection failures",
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
        timeline=[
            LogTimelineEvent(
                timestamp="2026-11-27T10:00:00",
                level="ERROR",
                source="database.py",
                event="Database connection pool exhausted",
            )
        ],
        evidence=["Connection pool exhausted"],
        missing_information=["Database connection utilization metrics"],
    )

    captured = {}

    def mock_generate(self, prompt, response_schema, error_message):
        captured["prompt"] = prompt
        captured["response_schema"] = response_schema
        captured["error_message"] = error_message
        return mock_result

    monkeypatch.setattr(
        "app.agents.log_analysis_agent.GeminiService.generate_structured_response",
        mock_generate,
    )

    return mock_result, captured


def test_log_analysis_agent_returns_structured_analysis(mock_analysis):
    mock_result, _ = mock_analysis

    agent = LogAnalysisAgent()

    result = agent.analyze(
        logs=[
            {
                "level": "ERROR",
                "message": "Connection pool exhausted",
                "source": "database.py",
                "timestamp": "2026-11-27T10:00:00",
            }
        ]
    )

    assert isinstance(result, LogAnalysisResponse)
    assert result.summary == mock_result.summary
    assert len(result.patterns) == 1
    assert len(result.anomalies) == 1
    assert len(result.timeline) == 1


def test_log_analysis_agent_formats_logs_correctly(mock_analysis):
    _, captured = mock_analysis

    agent = LogAnalysisAgent()

    agent.analyze(
        logs=[
            {
                "level": "ERROR",
                "message": "Connection pool exhausted",
                "source": "database.py",
                "timestamp": "2026-11-27T10:00:00",
            }
        ]
    )

    assert "[ERROR]" in captured["prompt"]
    assert "database.py" in captured["prompt"]
    assert "Connection pool exhausted" in captured["prompt"]
    assert captured["response_schema"] == LogAnalysisResponse
    assert "invalid log analysis response" in captured["error_message"]


def test_log_analysis_agent_handles_empty_logs(mock_analysis):
    _, captured = mock_analysis

    agent = LogAnalysisAgent()
    result = agent.analyze(logs=[])

    assert isinstance(result, LogAnalysisResponse)
    assert "No logs provided" in captured["prompt"]


def test_log_analysis_agent_propagates_gemini_failure(monkeypatch):
    def mock_generate(self, *args, **kwargs):
        raise RuntimeError("Gemini returned an empty response")

    monkeypatch.setattr(
        "app.agents.log_analysis_agent.GeminiService.generate_structured_response",
        mock_generate,
    )

    agent = LogAnalysisAgent()

    with pytest.raises(RuntimeError, match="empty response"):
        agent.analyze(logs=[])
