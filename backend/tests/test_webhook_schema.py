import pytest
from pydantic import ValidationError

from app.schemas.webhook import AlertWebhookPayload


def test_valid_alert_payload():
    payload = AlertWebhookPayload(
        source="grafana",
        application_name="payment-service",
        environment="production",
        alert_name="HighCPUUsage",
        description="CPU usage exceeded 90%",
        severity="critical",
        status="firing",
        fingerprint="payment-cpu-001",
    )

    assert payload.source == "grafana"
    assert payload.severity == "critical"
    assert payload.status == "firing"
    assert payload.labels == {}
    assert payload.annotations == {}


def test_invalid_severity_is_rejected():
    with pytest.raises(ValidationError):
        AlertWebhookPayload(
            source="grafana",
            application_name="payment-service",
            environment="production",
            alert_name="HighCPUUsage",
            severity="urgent",
            status="firing",
            fingerprint="payment-cpu-001",
        )


def test_invalid_status_is_rejected():
    with pytest.raises(ValidationError):
        AlertWebhookPayload(
            source="grafana",
            application_name="payment-service",
            environment="production",
            alert_name="HighCPUUsage",
            severity="critical",
            status="pending",
            fingerprint="payment-cpu-001",
        )


def test_fingerprint_is_required():
    with pytest.raises(ValidationError):
        AlertWebhookPayload(
            source="grafana",
            application_name="payment-service",
            environment="production",
            alert_name="HighCPUUsage",
            severity="critical",
            status="firing",
        )
