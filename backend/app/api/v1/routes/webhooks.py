import logging
import os
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models.application import Application
from app.models.incident import Incident
from app.models.alert_event import AlertEvent
from app.schemas.webhook import AlertWebhookPayload


logger = logging.getLogger(__name__)

def verify_webhook_secret(
    x_webhook_secret: str | None = Header(default=None, alias="X-Webhook-Secret"),
):
    expected_secret = os.getenv("WEBHOOK_SECRET")

    if not expected_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook authentication is not configured",
        )

    if not x_webhook_secret or not secrets.compare_digest(
        x_webhook_secret,
        expected_secret,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook authentication",
        )


router = APIRouter(
    dependencies=[Depends(verify_webhook_secret)],
    prefix="/webhooks",
    tags=["Webhooks"],
)


def _commit_or_raise(db: Session):
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Webhook database operation failed")
        raise


@router.post("/alerts", status_code=status.HTTP_200_OK)
def receive_alert(
    payload: AlertWebhookPayload,
    db: Session = Depends(get_db),
):
    try:
        application = db.query(Application).filter(
            Application.name == payload.application_name,
            Application.environment == payload.environment,
        ).first()

        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found",
            )

        alert_event = db.query(AlertEvent).filter(
            AlertEvent.source == payload.source,
            AlertEvent.fingerprint == payload.fingerprint,
        ).first()

        if payload.status == "resolved":
            if not alert_event:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No matching alert event found",
                )

            incident = db.query(Incident).filter(
                Incident.id == alert_event.incident_id,
            ).first()

            if not incident:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Associated incident not found",
                )

            if incident.application_id != application.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Alert does not match the associated application",
                )

            if alert_event.status == "resolved":
                return {
                    "message": "Alert already resolved",
                    "duplicate": True,
                    "incident": {
                        "id": incident.id,
                        "status": incident.status,
                        "title": incident.title,
                    },
                }

            alert_event.status = "resolved"

            if incident.status in {"open", "investigating"}:
                incident.status = "resolved"

            _commit_or_raise(db)
            db.refresh(incident)

            return {
                "message": "Alert resolved successfully",
                "duplicate": False,
                "incident": {
                    "id": incident.id,
                    "status": incident.status,
                    "title": incident.title,
                },
            }

        if alert_event:
            incident = db.query(Incident).filter(
                Incident.id == alert_event.incident_id,
            ).first()

            if not incident:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Associated incident not found",
                )

            if incident.application_id != application.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Alert does not match the associated application",
                )

            if alert_event.status == "firing":
                return {
                    "message": "Alert already received",
                    "duplicate": True,
                    "incident": {
                        "id": incident.id,
                        "status": incident.status,
                        "title": incident.title,
                    },
                }

            if incident.status == "closed":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot reopen an incident that is closed",
                )

            if incident.status == "resolved":
                incident.status = "open"

            incident.title = payload.alert_name
            incident.description = payload.description
            incident.severity = payload.severity
            alert_event.status = "firing"

            _commit_or_raise(db)
            db.refresh(incident)

            return {
                "message": "Previously resolved alert fired again",
                "duplicate": False,
                "incident": {
                    "id": incident.id,
                    "status": incident.status,
                    "title": incident.title,
                },
            }

        incident = Incident(
            application_id=application.id,
            title=payload.alert_name,
            description=payload.description,
            severity=payload.severity,
            status="open",
        )

        db.add(incident)
        db.flush()

        alert_event = AlertEvent(
            source=payload.source,
            fingerprint=payload.fingerprint,
            incident_id=incident.id,
            status="firing",
        )

        db.add(alert_event)
        _commit_or_raise(db)
        db.refresh(incident)

        return {
            "message": "Incident created from monitoring alert",
            "duplicate": False,
            "incident": {
                "id": incident.id,
                "status": incident.status,
                "title": incident.title,
            },
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        existing_event = db.query(AlertEvent).filter(
            AlertEvent.source == payload.source,
            AlertEvent.fingerprint == payload.fingerprint,
        ).first()

        if existing_event:
            existing_incident = db.query(Incident).filter(
                Incident.id == existing_event.incident_id,
            ).first()

            if existing_incident:
                return {
                    "message": "Alert already processed",
                    "duplicate": True,
                    "incident": {
                        "id": existing_incident.id,
                        "status": existing_incident.status,
                        "title": existing_incident.title,
                    },
                }

        logger.exception("Webhook database constraint violation")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Alert conflicts with an existing database record",
        )

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to process monitoring alert")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process monitoring alert",
        ) from exc


