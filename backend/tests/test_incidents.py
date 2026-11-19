def create_test_application(client):
    response = client.post(
        "/api/v1/applications/",
        json={
            "name": "Payment Service",
            "description": "Test application",
            "environment": "development",
        },
    )

    assert response.status_code == 201
    return response.json()


def test_create_incident(client):
    application = create_test_application(client)

    response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment API returning HTTP 500",
            "description": "Database connection pool exhausted",
            "severity": "critical",
        },
    )

    assert response.status_code == 201

    incident = response.json()

    assert incident["application_id"] == application["id"]
    assert incident["title"] == "Payment API returning HTTP 500"
    assert incident["severity"] == "critical"
    assert incident["status"] == "open"


def test_create_incident_for_nonexistent_application(client):
    response = client.post(
        "/api/v1/applications/999/incidents",
        json={
            "title": "Test incident",
            "severity": "high",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_invalid_incident_severity(client):
    application = create_test_application(client)

    response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Test incident",
            "severity": "urgent",
        },
    )

    assert response.status_code == 422


def test_get_incident(client):
    application = create_test_application(client)

    create_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database timeout",
            "severity": "high",
        },
    )

    incident_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/incidents/{incident_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == incident_id
    assert response.json()["title"] == "Database timeout"


def test_get_nonexistent_incident(client):
    response = client.get("/api/v1/incidents/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"


def test_ingest_log(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment failure",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.post(
        f"/api/v1/incidents/{incident_id}/logs",
        json={
            "level": "ERROR",
            "message": "Database connection pool exhausted",
            "source": "payment-service/database.py",
        },
    )

    assert response.status_code == 201

    log = response.json()

    assert log["incident_id"] == incident_id
    assert log["level"] == "ERROR"
    assert log["message"] == "Database connection pool exhausted"
    assert log["source"] == "payment-service/database.py"


def test_ingest_log_for_nonexistent_incident(client):
    response = client.post(
        "/api/v1/incidents/999/logs",
        json={
            "level": "ERROR",
            "message": "Something went wrong",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"


def test_invalid_log_level(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment failure",
            "severity": "high",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.post(
        f"/api/v1/incidents/{incident_id}/logs",
        json={
            "level": "INVALID",
            "message": "Test log",
        },
    )

    assert response.status_code == 422


def test_get_incident_logs(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment failure",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    # Ingest first log
    client.post(
        f"/api/v1/incidents/{incident_id}/logs",
        json={
            "level": "ERROR",
            "message": "Connection pool exhausted",
            "source": "database.py",
        },
    )

    # Ingest second log
    client.post(
        f"/api/v1/incidents/{incident_id}/logs",
        json={
            "level": "WARNING",
            "message": "Database latency is high",
            "source": "monitor.py",
        },
    )

    response = client.get(
        f"/api/v1/incidents/{incident_id}/logs"
    )

    assert response.status_code == 200

    logs = response.json()

    assert len(logs) == 2
    assert logs[0]["incident_id"] == incident_id
    assert logs[1]["incident_id"] == incident_id

    messages = [log["message"] for log in logs]

    assert "Connection pool exhausted" in messages
    assert "Database latency is high" in messages


def test_get_logs_for_nonexistent_incident(client):
    response = client.get("/api/v1/incidents/999/logs")

    assert response.status_code == 404


def test_get_all_incidents(client):
    application = create_test_application(client)

    client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Incident One",
            "severity": "low",
        },
    )

    client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Incident Two",
            "severity": "high",
        },
    )

    response = client.get("/api/v1/incidents")

    assert response.status_code == 200
    assert len(response.json()) == 2
