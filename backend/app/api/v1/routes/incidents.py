import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models.application import Application
from app.models.incident import Incident
from app.models.log_entry import LogEntry
from app.schemas.incident import IncidentCreate, IncidentResponse
from app.schemas.log_entry import LogEntryCreate, LogEntryResponse


logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Incidents"]
)


@router.post(
    "/applications/{application_id}/incidents",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_incident(
    application_id: int,
    incident_data: IncidentCreate,
    db: Session = Depends(get_db)
):
    application = db.query(Application).filter(
        Application.id == application_id
    ).first()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found"
        )

    new_incident = Incident(
        application_id=application_id,
        title=incident_data.title,
        description=incident_data.description,
        severity=incident_data.severity,
        status="open"
    )

    db.add(new_incident)

    try:
        db.commit()
        db.refresh(new_incident)

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to create incident")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create incident"
        ) from exc

    return new_incident


@router.get(
    "/incidents",
    response_model=list[IncidentResponse]
)
def get_incidents(db: Session = Depends(get_db)):
    return db.query(Incident).order_by(
        Incident.created_at.desc()
    ).all()


@router.get(
    "/incidents/{incident_id}",
    response_model=IncidentResponse
)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found"
        )

    return incident


@router.post(
    "/incidents/{incident_id}/logs",
    response_model=LogEntryResponse,
    status_code=status.HTTP_201_CREATED
)
def ingest_log(
    incident_id: int,
    log_data: LogEntryCreate,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found"
        )

    new_log = LogEntry(
        incident_id=incident_id,
        level=log_data.level,
        message=log_data.message,
        source=log_data.source,
        timestamp=log_data.timestamp
    )

    db.add(new_log)

    try:
        db.commit()
        db.refresh(new_log)

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to ingest log entry")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to ingest log entry"
        ) from exc

    return new_log


@router.get(
    "/incidents/{incident_id}/logs",
    response_model=list[LogEntryResponse]
)
def get_incident_logs(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found"
        )

    return db.query(LogEntry).filter(
        LogEntry.incident_id == incident_id
    ).order_by(
        LogEntry.timestamp.asc()
    ).all()
