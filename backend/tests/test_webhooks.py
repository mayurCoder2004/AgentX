import os
import pytest


@pytest.fixture(autouse=True)
def configure_webhook_secret(monkeypatch):
    monkeypatch.setenv("WEBHOOK_SECRET", "agentx-test-webhook-secret")


WEBHOOK_HEADERS = {
    "X-Webhook-Secret": "agentx-test-webhook-secret"
}

def create_application(client, name="payment-service", environment="production"):
    response = client.post(
        "/api/v1/applications/",
        json={
            "name": name,
            "environment": environment,
            "description": "Payment processing service",
        },
    )
    assert response.status_code == 201
    return response.json()


def create_alert_payload(**overrides):
    payload = {
        "source": "grafana",
        "application_name": "payment-service",
        "environment": "production",
        "alert_name": "HighCPUUsage",
        "description": "CPU usage exceeded 90%",
        "severity": "critical",
        "status": "firing",
        "fingerprint": "payment-cpu-001",
    }
    payload.update(overrides)
    return payload


def test_firing_alert_creates_incident(client):
    create_application(client)

    response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(), headers=WEBHOOK_HEADERS,
    )

    assert response.status_code == 200
    data = response.json()

    assert data["duplicate"] is False
    assert data["incident"]["title"] == "HighCPUUsage"
    assert data["incident"]["status"] == "open"

    db = client.testing_session()
    try:
        from app.models.incident import Incident
        from app.models.alert_event import AlertEvent

        assert db.query(Incident).count() == 1
        assert db.query(AlertEvent).count() == 1
    finally:
        db.close()


def test_duplicate_firing_alert_does_not_create_incident(client):
    create_application(client)
    payload = create_alert_payload()

    first_response = client.post("/api/v1/webhooks/alerts", json=payload, headers=WEBHOOK_HEADERS)
    second_response = client.post("/api/v1/webhooks/alerts", json=payload, headers=WEBHOOK_HEADERS)

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert second_response.json()["duplicate"] is True

    assert (
        first_response.json()["incident"]["id"]
        == second_response.json()["incident"]["id"]
    )

    db = client.testing_session()
    try:
        from app.models.incident import Incident
        assert db.query(Incident).count() == 1
    finally:
        db.close()


def test_resolved_alert_updates_incident(client):
    create_application(client)

    firing_response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(), headers=WEBHOOK_HEADERS,
    )

    resolved_payload = create_alert_payload(status="resolved")

    response = client.post(
        "/api/v1/webhooks/alerts",
        json=resolved_payload, headers=WEBHOOK_HEADERS,
    )

    assert firing_response.status_code == 200
    assert response.status_code == 200
    assert response.json()["incident"]["status"] == "resolved"

    db = client.testing_session()
    try:
        from app.models.incident import Incident
        from app.models.alert_event import AlertEvent

        incident = db.query(Incident).first()
        alert_event = db.query(AlertEvent).first()

        assert incident.status == "resolved"
        assert alert_event.status == "resolved"
    finally:
        db.close()


def test_alert_for_unknown_application_returns_404(client):
    response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(), headers=WEBHOOK_HEADERS,
    )

    assert response.status_code == 404


def test_resolved_alert_without_matching_fingerprint_returns_404(client):
    create_application(client)

    response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(status="resolved"), headers=WEBHOOK_HEADERS,
    )

    assert response.status_code == 404


def test_resolved_alert_firing_again_reopens_incident(client):
    create_application(client)
    payload = create_alert_payload()

    client.post("/api/v1/webhooks/alerts", json=payload, headers=WEBHOOK_HEADERS)

    client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(status="resolved"), headers=WEBHOOK_HEADERS,
    )

    response = client.post(
        "/api/v1/webhooks/alerts",
        json=payload, headers=WEBHOOK_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["duplicate"] is False
    assert response.json()["incident"]["status"] == "open"

    db = client.testing_session()
    try:
        from app.models.incident import Incident
        from app.models.alert_event import AlertEvent

        assert db.query(Incident).count() == 1
        assert db.query(AlertEvent).first().status == "firing"
    finally:
        db.close()


def test_fingerprint_cannot_be_used_for_another_application(client):
    create_application(client)

    client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(), headers=WEBHOOK_HEADERS,
    )

    create_application(
        client,
        name="inventory-service",
        environment="production",
    )

    response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(
            application_name="inventory-service",
        ),
        headers=WEBHOOK_HEADERS,
    )

    assert response.status_code == 409

def test_webhook_accepts_valid_secret(client):
    create_application(client)

    response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(),
        headers=WEBHOOK_HEADERS,
    )

    assert response.status_code == 200


def test_webhook_rejects_missing_secret(client):
    response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(),
    )

    assert response.status_code == 401


def test_webhook_rejects_invalid_secret(client):
    response = client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(),
        headers={"X-Webhook-Secret": "wrong-secret"},
    )

    assert response.status_code == 401



def test_duplicate_resolved_alert_is_idempotent(client):
    create_application(client)

    client.post(
        "/api/v1/webhooks/alerts",
        json=create_alert_payload(),
        headers=WEBHOOK_HEADERS,
    )

    resolved_payload = create_alert_payload(status="resolved")

    first_response = client.post(
        "/api/v1/webhooks/alerts",
        json=resolved_payload,
        headers=WEBHOOK_HEADERS,
    )

    second_response = client.post(
        "/api/v1/webhooks/alerts",
        json=resolved_payload,
        headers=WEBHOOK_HEADERS,
    )

    assert first_response.status_code == 200
    assert first_response.json()["duplicate"] is False

    assert second_response.status_code == 200
    assert second_response.json()["duplicate"] is True
    assert second_response.json()["incident"]["status"] == "resolved"

    db = client.testing_session()
    try:
        from app.models.incident import Incident
        from app.models.alert_event import AlertEvent

        assert db.query(Incident).count() == 1
        assert db.query(Incident).first().status == "resolved"
        assert db.query(AlertEvent).first().status == "resolved"
    finally:
        db.close()
