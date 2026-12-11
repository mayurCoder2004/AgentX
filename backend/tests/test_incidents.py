from app.models.investigation import Investigation
from app.schemas.ai_investigation import (
    InvestigationFinding,
    InvestigationRecommendation,
)
from app.schemas.rca import RCAResponse
from app.schemas.remediation import RemediationAction, RemediationResponse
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


def test_investigate_incident_success(client, monkeypatch):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment API returning HTTP 500",
            "description": "Database connection pool exhausted",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    # Add logs to the incident
    client.post(
        f"/api/v1/incidents/{incident_id}/logs",
        json={
            "level": "ERROR",
            "message": "Connection pool exhausted",
            "source": "database.py",
        },
    )

    # Mock RCA Agent response
    mock_result = RCAResponse(
        root_cause="Database connection pool exhaustion",
        confidence_score=95,
        summary="The payment service cannot acquire database connections.",
        evidence=["Connection pool exhausted log entry"],
        findings=[
            InvestigationFinding(
                finding="Connection pool is exhausted",
                evidence="Connection pool exhausted log entry",
            )
        ],
        alternative_hypotheses=["Long-running database queries"],
        missing_information=[],
        recommendations=[
            InvestigationRecommendation(
                action="Increase connection pool capacity",
                reason="More connections may handle the current load",
            )
        ],
    )

    mock_remediation = RemediationResponse(
        summary="Inspect database connections before changing configuration.",
        actions=[
            RemediationAction(
                title="Inspect active database connections",
                description="Review active and idle database connections.",
                risk_level="low",
                reason="Identify connection usage before making changes.",
                prerequisites=["Database monitoring access"],
                rollback_plan="No changes are made during inspection.",
                approval_required=True,
            )
        ],
        requires_human_approval=True,
        safety_notes=["Do not modify database settings without approval."],
    )

    def mock_analyze(self, **kwargs):
        return {
            "log_analysis": None,
            "rca": mock_result,
            "remediation": mock_remediation,
            "routing_decision": "generate_remediation",
            "review_reason": None,
        }

    monkeypatch.setattr(
        "app.api.v1.routes.incidents.InvestigationWorkflow.run",
        mock_analyze,
    )

    # Trigger investigation
    response = client.post(
        f"/api/v1/incidents/{incident_id}/investigate"
    )

    assert response.status_code == 201

    data = response.json()

    assert data["incident_id"] == incident_id
    assert data["status"] == "completed"
    assert data["root_cause"] == "Database connection pool exhaustion"
    assert data["confidence_score"] == 95
    assert data["summary"] == "The payment service cannot acquire database connections."
    assert len(data["findings"]) == 1
    assert len(data["recommendations"]) == 1

    # Verify remediation plan was persisted and returned.
    assert data["remediation_summary"] == mock_remediation.summary
    assert len(data["remediation_actions"]) == 1
    assert data["remediation_actions"][0]["title"] == "Inspect active database connections"
    assert data["remediation_actions"][0]["approval_required"] is True
    assert data["safety_notes"] == mock_remediation.safety_notes
    assert data["requires_human_approval"] is True

    # Verify incident status changed
    incident_check = client.get(
        f"/api/v1/incidents/{incident_id}"
    )

    assert incident_check.json()["status"] == "investigating"

def test_investigate_nonexistent_incident(client):
    response = client.post(
        "/api/v1/incidents/999/investigate"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"

def test_investigate_incident_gemini_failure(client, monkeypatch):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment API failure",
            "description": "Payments are failing",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    def mock_analyze(self, **kwargs):
        raise RuntimeError("Simulated RCA Agent failure")

    monkeypatch.setattr(
        "app.api.v1.routes.incidents.InvestigationWorkflow.run",
        mock_analyze,
    )

    response = client.post(
        f"/api/v1/incidents/{incident_id}/investigate"
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI investigation failed. Please try again later."
    )

    # Verify the failed investigation was persisted
    db = client.testing_session()
    investigation = db.query(Investigation).filter(
        Investigation.incident_id == incident_id
    ).first()

    assert investigation is not None
    assert investigation.status == "failed"
    assert investigation.started_at is not None
    assert investigation.completed_at is not None

    db.close()

def test_get_incident_investigations_empty(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database timeout",
            "severity": "high",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.get(
        f"/api/v1/incidents/{incident_id}/investigations"
    )

    assert response.status_code == 200
    assert response.json() == []

def test_get_incident_investigations_not_found(client):
    response = client.get(
        "/api/v1/incidents/999999/investigations"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"

def test_get_incident_investigations_with_records(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database timeout",
            "severity": "high",
        },
    )

    incident_id = incident_response.json()["id"]

    # Insert an investigation directly into the test database
    db = client.testing_session()

    investigation = Investigation(
        incident_id=incident_id,
        status="completed",
        root_cause="Database connection pool exhausted",
        summary="Connections were not released properly.",
        confidence_score=95,
        findings=[
            {
                "finding": "Connection pool reached its limit",
                "evidence": "Timeout errors in logs",
            }
        ],
        recommendations=[
            {
                "action": "Increase connection pool size",
                "reason": "Reduce connection exhaustion",
            }
        ],
    )

    db.add(investigation)
    db.commit()
    db.refresh(investigation)

    investigation_id = investigation.id
    db.close()

    # Retrieve investigation history through the API
    response = client.get(
        f"/api/v1/incidents/{incident_id}/investigations"
    )

    assert response.status_code == 200

    investigations = response.json()
    assert len(investigations) == 1
    assert investigations[0]["id"] == investigation_id
    assert investigations[0]["status"] == "completed"
    assert investigations[0]["root_cause"] == "Database connection pool exhausted"
    assert investigations[0]["confidence_score"] == 95
    assert investigations[0]["findings"][0]["finding"] == "Connection pool reached its limit"

def test_get_investigation_by_id(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database timeout",
            "severity": "high",
        },
    )

    incident_id = incident_response.json()["id"]

    db = client.testing_session()

    investigation = Investigation(
        incident_id=incident_id,
        status="completed",
        root_cause="Database connection pool exhausted",
        summary="Connections were not released properly.",
        confidence_score=95,
        findings=[
            {
                "finding": "Connection pool reached its limit",
                "evidence": "Timeout errors in logs",
            }
        ],
        recommendations=[
            {
                "action": "Increase connection pool size",
                "reason": "Reduce connection exhaustion",
            }
        ],
    )

    db.add(investigation)
    db.commit()
    db.refresh(investigation)

    investigation_id = investigation.id
    db.close()

    response = client.get(
        f"/api/v1/investigations/{investigation_id}"
    )

    assert response.status_code == 200
    data = response.json()

    assert data["id"] == investigation_id
    assert data["incident_id"] == incident_id
    assert data["status"] == "completed"
    assert data["root_cause"] == "Database connection pool exhausted"
    assert data["confidence_score"] == 95
    assert data["summary"] == "Connections were not released properly."
    assert data["findings"][0]["finding"] == "Connection pool reached its limit"
    assert data["recommendations"][0]["action"] == "Increase connection pool size"

def test_get_investigation_not_found(client):
    response = client.get(
        "/api/v1/investigations/999999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Investigation not found"

def test_update_incident_status_open_to_investigating(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database timeout",
            "severity": "high",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "investigating"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "investigating"

def test_update_incident_status_investigating_to_resolved(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment service failure",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    # First transition: open -> investigating
    client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "investigating"},
    )

    # Second transition: investigating -> resolved
    response = client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "resolved"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"

def test_reopen_resolved_incident(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment service failure",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    # open -> investigating
    client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "investigating"},
    )

    # investigating -> resolved
    client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "resolved"},
    )

    # resolved -> open
    response = client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "open"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "open"

def test_reject_invalid_incident_status_transition(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database failure",
            "severity": "high",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "resolved"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot transition incident from 'open' to 'resolved'"
    )

def test_closed_incident_cannot_be_reopened(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment service failure",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    # open -> investigating
    client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "investigating"},
    )

    # investigating -> resolved
    client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "resolved"},
    )

    # resolved -> closed
    close_response = client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "closed"},
    )

    assert close_response.status_code == 200
    assert close_response.json()["status"] == "closed"

    # closed -> open should be rejected
    reopen_response = client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "open"},
    )

    assert reopen_response.status_code == 400
    assert reopen_response.json()["detail"] == (
        "Cannot transition incident from 'closed' to 'open'"
    )

def test_update_incident_with_invalid_status_value(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database failure",
            "severity": "high",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "pending"},
    )

    assert response.status_code == 422

def test_update_status_for_nonexistent_incident(client):
    response = client.patch(
        "/api/v1/incidents/999999/status",
        json={"status": "investigating"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"

def create_completed_investigation_with_remediation(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database connection failure",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    db = client.testing_session()

    investigation = Investigation(
        incident_id=incident_id,
        status="completed",
        remediation_summary="Inspect database connections.",
        remediation_actions=[
            {
                "title": "Inspect active connections",
                "description": "Review database connection usage.",
                "risk_level": "low",
                "reason": "Identify connection exhaustion.",
                "prerequisites": ["Database monitoring access"],
                "rollback_plan": "No changes are made.",
                "approval_required": True,
            }
        ],
        requires_human_approval=True,
        remediation_approval_status="pending",
    )

    db.add(investigation)
    db.commit()
    db.refresh(investigation)

    investigation_id = investigation.id
    db.close()

    return investigation_id


def test_approve_remediation(client):
    investigation_id = create_completed_investigation_with_remediation(client)

    response = client.post(
        f"/api/v1/investigations/{investigation_id}/approve-remediation"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["remediation_approval_status"] == "approved"
    assert data["remediation_approved_at"] is not None
    assert data["remediation_rejection_reason"] is None


def test_reject_remediation(client):
    investigation_id = create_completed_investigation_with_remediation(client)

    response = client.post(
        f"/api/v1/investigations/{investigation_id}/reject-remediation",
        json={"rejection_reason": "Insufficient evidence to proceed."},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["remediation_approval_status"] == "rejected"
    assert data["remediation_approved_at"] is None
    assert data["remediation_rejection_reason"] == (
        "Insufficient evidence to proceed."
    )


def test_cannot_approve_remediation_twice(client):
    investigation_id = create_completed_investigation_with_remediation(client)

    first_response = client.post(
        f"/api/v1/investigations/{investigation_id}/approve-remediation"
    )

    second_response = client.post(
        f"/api/v1/investigations/{investigation_id}/approve-remediation"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 409


def test_cannot_reject_already_approved_remediation(client):
    investigation_id = create_completed_investigation_with_remediation(client)

    client.post(
        f"/api/v1/investigations/{investigation_id}/approve-remediation"
    )

    response = client.post(
        f"/api/v1/investigations/{investigation_id}/reject-remediation",
        json={"rejection_reason": "Changing the previous decision."},
    )

    assert response.status_code == 409


def test_approve_nonexistent_investigation(client):
    response = client.post(
        "/api/v1/investigations/999999/approve-remediation"
    )

    assert response.status_code == 404


def test_reject_remediation_without_completed_plan(client):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={"title": "Test incident", "severity": "high"},
    )

    db = client.testing_session()

    investigation = Investigation(
        incident_id=incident_response.json()["id"],
        status="completed",
        remediation_approval_status="pending",
    )

    db.add(investigation)
    db.commit()
    db.refresh(investigation)

    investigation_id = investigation.id
    db.close()

    response = client.post(
        f"/api/v1/investigations/{investigation_id}/reject-remediation",
        json={"rejection_reason": "No remediation plan exists."},
    )

    assert response.status_code == 400


def test_reject_remediation_with_blank_reason(client):
    investigation_id = create_completed_investigation_with_remediation(client)

    response = client.post(
        f"/api/v1/investigations/{investigation_id}/reject-remediation",
        json={"rejection_reason": "   "},
    )

    assert response.status_code == 422


def test_investigate_incident_requires_human_review(client, monkeypatch):
    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Payment API failure",
            "description": "Database connection errors",
            "severity": "critical",
        },
    )

    incident_id = incident_response.json()["id"]

    mock_result = RCAResponse(
        root_cause="Possible database connection exhaustion",
        confidence_score=65,
        summary="Available logs are insufficient to confirm the root cause.",
        evidence=["Repeated database connection timeout"],
        findings=[
            InvestigationFinding(
                finding="Database connection timeouts detected",
                evidence="Repeated database connection timeout",
            )
        ],
        alternative_hypotheses=["Database network instability"],
        missing_information=["Database connection metrics"],
        recommendations=[],
    )

    def mock_analyze(self, **kwargs):
        return {
            "log_analysis": None,
            "rca": mock_result,
            "remediation": None,
            "routing_decision": "human_review",
            "review_reason": (
                "RCA confidence is below the required threshold: 65% "
                "Additional information is required: Database connection metrics"
            ),
        }

    monkeypatch.setattr(
        "app.api.v1.routes.incidents.InvestigationWorkflow.run",
        mock_analyze,
    )

    response = client.post(
        f"/api/v1/incidents/{incident_id}/investigate"
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "completed"
    assert data["confidence_score"] == 65
    assert data["review_reason"] is not None
    assert "65%" in data["review_reason"]
    assert "Database connection metrics" in data["review_reason"]

    assert data["remediation_summary"] is None
    assert data["remediation_actions"] is None
    assert data["safety_notes"] is None
    assert data["requires_human_approval"] is False

    # Verify that the review reason was persisted in the database.
    db = client.testing_session()

    investigation = db.query(Investigation).filter(
        Investigation.incident_id == incident_id
    ).first()

    assert investigation is not None
    assert investigation.review_reason == data["review_reason"]
    assert investigation.remediation_summary is None
    assert investigation.remediation_actions is None

    investigation_id = investigation.id
    db.close()

    # Verify that investigation retrieval returns the persisted reason.
    history_response = client.get(
        f"/api/v1/investigations/{investigation_id}"
    )

    assert history_response.status_code == 200
    assert history_response.json()["review_reason"] == data["review_reason"]

def test_streaming_investigation_success(client, monkeypatch):
    from app.workflows.investigation_workflow import InvestigationWorkflow

    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database connection failure",
            "severity": "critical",
        },
    )
    incident_id = incident_response.json()["id"]

    rca_result = RCAResponse(
        root_cause="Database connection pool exhausted",
        confidence_score=90,
        summary="Database connections were exhausted.",
        evidence=["Connection timeout in logs"],
        findings=[
            InvestigationFinding(
                finding="Connection pool exhausted",
                evidence="Connection timeout in logs",
            )
        ],
        alternative_hypotheses=[],
        missing_information=[],
        recommendations=[
            InvestigationRecommendation(
                action="Increase connection pool capacity",
                reason="Current capacity is insufficient.",
            )
        ],
    )

    remediation_result = RemediationResponse(
        summary="Restore database connection capacity.",
        actions=[
            RemediationAction(
                title="Increase connection pool",
                description="Increase the configured connection pool size.",
                risk_level="medium",
                reason="Reduce connection exhaustion.",
                prerequisites=["Review database capacity"],
                rollback_plan="Restore the previous pool size.",
                approval_required=True,
            )
        ],
        requires_human_approval=True,
        safety_notes=["Requires human approval."],
    )

    async def mock_stream(self, **kwargs):
        yield {"log_analysis": {"log_analysis": {"summary": "Logs analyzed"}}}
        yield {"rca": {"rca": rca_result}}
        yield {
            "remediation_routing": {
                "routing_decision": "generate_remediation",
                "review_reason": None,
            }
        }
        yield {"remediation": {"remediation": remediation_result}}

    monkeypatch.setattr(
        InvestigationWorkflow,
        "stream",
        mock_stream,
    )

    response = client.post(
        f"/api/v1/incidents/{incident_id}/investigate/stream",
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: started" in response.text
    assert '"node": "log_analysis"' in response.text
    assert '"node": "rca"' in response.text
    assert '"node": "remediation"' in response.text
    assert "event: completed" in response.text

    db = client.testing_session()
    try:
        investigation = db.query(Investigation).filter(
            Investigation.incident_id == incident_id
        ).one()

        assert investigation.status == "completed"
        assert investigation.root_cause == rca_result.root_cause
        assert investigation.confidence_score == 90
        assert investigation.remediation_summary == remediation_result.summary
        assert investigation.requires_human_approval is True
        assert investigation.completed_at is not None
    finally:
        db.close()


def test_streaming_investigation_not_found(client):
    response = client.post(
        "/api/v1/incidents/999/investigate/stream",
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"


def test_streaming_investigation_failure(client, monkeypatch):
    from app.workflows.investigation_workflow import InvestigationWorkflow

    application = create_test_application(client)

    incident_response = client.post(
        f"/api/v1/applications/{application['id']}/incidents",
        json={
            "title": "Database connection failure",
            "severity": "critical",
        },
    )
    incident_id = incident_response.json()["id"]

    async def failing_stream(self, **kwargs):
        raise RuntimeError("Simulated workflow failure")
        yield {}

    monkeypatch.setattr(
        InvestigationWorkflow,
        "stream",
        failing_stream,
    )

    response = client.post(
        f"/api/v1/incidents/{incident_id}/investigate/stream",
    )

    assert response.status_code == 200
    assert "event: started" in response.text
    assert "event: failed" in response.text
    assert "Investigation failed" in response.text

    db = client.testing_session()
    try:
        investigation = db.query(Investigation).filter(
            Investigation.incident_id == incident_id
        ).one()

        assert investigation.status == "failed"
        assert investigation.completed_at is not None
    finally:
        db.close()
