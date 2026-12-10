from datetime import datetime, timezone

from app.models.application import Application
from app.models.incident import Incident
from app.models.investigation import Investigation
from app.services.investigation_memory_service import InvestigationMemoryService


def create_application(db, name):
    application = Application(name=name)
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


def create_incident(db, application_id, title):
    incident = Incident(
        application_id=application_id,
        title=title,
        description=f"Description for {title}",
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def create_investigation(
    db,
    incident_id,
    status="completed",
    root_cause="Database connection pool exhausted",
    completed_at=None,
):
    investigation = Investigation(
        incident_id=incident_id,
        status=status,
        root_cause=root_cause,
        summary="Database connections were exhausted.",
        confidence_score=90,
        findings=[{"finding": "Connection pool exhausted"}],
        recommendations=[{"action": "Increase pool capacity"}],
        completed_at=completed_at,
    )
    db.add(investigation)
    db.commit()
    db.refresh(investigation)
    return investigation


def test_retrieves_only_valid_same_application_history(client):
    db = client.testing_session()

    try:
        application = create_application(db, "AgentX Test Application")
        another_application = create_application(
            db,
            "Another Test Application",
        )

        historical_incident = create_incident(
            db,
            application.id,
            "Database connection failure",
        )
        current_incident = create_incident(
            db,
            application.id,
            "Current database incident",
        )
        unrelated_incident = create_incident(
            db,
            another_application.id,
            "Another application's incident",
        )
        failed_incident = create_incident(
            db,
            application.id,
            "Failed investigation",
        )
        running_incident = create_incident(
            db,
            application.id,
            "Running investigation",
        )
        missing_rca_incident = create_incident(
            db,
            application.id,
            "Investigation without RCA",
        )

        create_investigation(
            db,
            historical_incident.id,
            completed_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
        )
        create_investigation(
            db,
            current_incident.id,
            completed_at=datetime(2026, 12, 2, tzinfo=timezone.utc),
        )
        create_investigation(
            db,
            unrelated_incident.id,
            completed_at=datetime(2026, 12, 3, tzinfo=timezone.utc),
        )
        create_investigation(
            db,
            failed_incident.id,
            status="failed",
            completed_at=None,
        )
        create_investigation(
            db,
            running_incident.id,
            status="running",
            completed_at=None,
        )
        create_investigation(
            db,
            missing_rca_incident.id,
            root_cause=None,
            completed_at=datetime(2026, 12, 4, tzinfo=timezone.utc),
        )

        service = InvestigationMemoryService()

        result = service.retrieve_recent_investigations(
            db=db,
            application_id=application.id,
            exclude_incident_id=current_incident.id,
        )

        assert len(result) == 1
        assert result[0]["incident_title"] == "Database connection failure"
        assert result[0]["root_cause"] == (
            "Database connection pool exhausted"
        )
        assert result[0]["confidence_score"] == 90

    finally:
        db.close()


def test_respects_limit_and_returns_newest_first(client):
    db = client.testing_session()

    try:
        application = create_application(db, "Memory Ordering Application")

        for day in range(1, 5):
            incident = create_incident(
                db,
                application.id,
                f"Historical incident {day}",
            )
            create_investigation(
                db,
                incident.id,
                root_cause=f"Root cause {day}",
                completed_at=datetime(
                    2026,
                    12,
                    day,
                    tzinfo=timezone.utc,
                ),
            )

        current_incident = create_incident(
            db,
            application.id,
            "Current incident",
        )

        service = InvestigationMemoryService()

        result = service.retrieve_recent_investigations(
            db=db,
            application_id=application.id,
            exclude_incident_id=current_incident.id,
            limit=2,
        )

        assert len(result) == 2
        assert result[0]["incident_title"] == "Historical incident 4"
        assert result[1]["incident_title"] == "Historical incident 3"

    finally:
        db.close()


def test_returns_empty_list_when_no_history_exists(client):
    db = client.testing_session()

    try:
        application = create_application(db, "New Application")
        current_incident = create_incident(
            db,
            application.id,
            "First incident",
        )

        service = InvestigationMemoryService()

        result = service.retrieve_recent_investigations(
            db=db,
            application_id=application.id,
            exclude_incident_id=current_incident.id,
        )

        assert result == []

    finally:
        db.close()
