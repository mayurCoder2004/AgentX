import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.db.database import SessionLocal
from app.models.application import Application
from app.models.incident import Incident
from app.models.investigation import Investigation
from app.models.log_entry import LogEntry
from app.services.investigation_memory_service import InvestigationMemoryService
from app.schemas.incident import IncidentCreate, IncidentResponse, IncidentStatusUpdate
from app.schemas.investigation import InvestigationResponse
from app.schemas.log_entry import LogEntryCreate, LogEntryResponse
from app.schemas.remediation import RemediationRejectionRequest
from app.workflows.investigation_workflow import InvestigationWorkflow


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


@router.post(
    "/incidents/{incident_id}/investigate",
    response_model=InvestigationResponse,
    status_code=status.HTTP_201_CREATED
)
def investigate_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    # 1. Fetch the incident
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found"
        )

    # 2. Fetch the incident's logs
    logs = db.query(LogEntry).filter(
        LogEntry.incident_id == incident_id
    ).order_by(
        LogEntry.timestamp.asc()
    ).all()

    # 3. Create an investigation record
    investigation = Investigation(
        incident_id=incident_id,
        status="running",
        started_at=datetime.now(timezone.utc),
    )

    incident.status = "investigating"

    db.add(investigation)

    try:
        db.commit()
        db.refresh(investigation)

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to create investigation record")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start investigation"
        ) from exc

    # 4. Convert logs into dictionaries for Gemini
    formatted_logs = [
        {
            "level": log.level,
            "message": log.message,
            "source": log.source,
            "timestamp": log.timestamp.isoformat()
            if log.timestamp else None,
        }
        for log in logs
    ]

    # 5. Retrieve historical investigation context
    historical_context = []

    try:
        memory_service = InvestigationMemoryService()

        historical_context = memory_service.retrieve_recent_investigations(
            db=db,
            application_id=incident.application_id,
            exclude_incident_id=incident.id,
            limit=5,
        )

        logger.info(
            "Retrieved %s historical investigations for incident %s",
            len(historical_context),
            incident_id,
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "Historical memory retrieval failed for incident %s. "
            "Continuing without historical context.",
            incident_id,
        )

    # 6. Run the AI investigation
    try:
        workflow = InvestigationWorkflow()

        workflow_result = workflow.run(
            incident_title=incident.title,
            incident_description=incident.description,
            logs=formatted_logs,
            historical_context=historical_context,
        )

        ai_result = workflow_result["rca"]
        remediation_result = workflow_result["remediation"]
        routing_decision = workflow_result["routing_decision"]
        review_reason = workflow_result["review_reason"]

    except Exception as exc:
        logger.exception(
            "AI investigation failed for incident %s",
            incident_id,
        )

        investigation.status = "failed"
        investigation.completed_at = datetime.now(timezone.utc)

        try:
            db.commit()

        except SQLAlchemyError:
            db.rollback()
            logger.exception(
                "Failed to save investigation failure status"
            )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI investigation failed. Please try again later."
        ) from exc

    # 6. Save the AI results
    investigation.root_cause = ai_result.root_cause
    investigation.summary = ai_result.summary
    investigation.confidence_score = ai_result.confidence_score

    investigation.findings = [
        finding.model_dump()
        for finding in ai_result.findings
    ]

    investigation.recommendations = [
        recommendation.model_dump()
        for recommendation in ai_result.recommendations
    ]

    # Save remediation only when the graph selects that route
    if routing_decision == "generate_remediation" and remediation_result is not None:
        investigation.remediation_summary = remediation_result.summary
        investigation.remediation_actions = [
            action.model_dump() for action in remediation_result.actions
        ]
        investigation.safety_notes = remediation_result.safety_notes
        investigation.requires_human_approval = True
    else:
        investigation.remediation_summary = None
        investigation.remediation_actions = None
        investigation.safety_notes = None
        investigation.requires_human_approval = False
        investigation.review_reason = review_reason

        logger.info(
            "Investigation %s requires human review: %s",
            investigation.id,
            review_reason,
        )

    investigation.status = "completed"
    investigation.completed_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(investigation)

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to save AI investigation results")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save investigation results"
        ) from exc

    return investigation



@router.post(
    "/incidents/{incident_id}/investigate/stream",
)
def investigate_incident_stream(
    incident_id: int,
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    logs = db.query(LogEntry).filter(
        LogEntry.incident_id == incident_id
    ).order_by(LogEntry.timestamp.asc()).all()

    formatted_logs = [
        {
            "level": log.level,
            "message": log.message,
            "source": log.source,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        }
        for log in logs
    ]

    historical_context = []

    try:
        historical_context = (
            InvestigationMemoryService().retrieve_recent_investigations(
                db=db,
                application_id=incident.application_id,
                exclude_incident_id=incident.id,
                limit=5,
            )
        )
    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "Historical memory retrieval failed for incident %s",
            incident_id,
        )

    investigation = Investigation(
        incident_id=incident_id,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    incident.status = "investigating"
    db.add(investigation)

    try:
        db.commit()
        db.refresh(investigation)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to create streaming investigation")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start investigation",
        ) from exc

    investigation_id = investigation.id
    incident_title = incident.title
    incident_description = incident.description

    async def event_stream():
        stream_db = SessionLocal()

        def send_event(event_name: str, data: dict) -> str:
            return (
                f"event: {event_name}\n"
                f"data: {json.dumps(data, default=str)}\n\n"
            )

        collected_state = {}

        try:
            yield send_event(
                "started",
                {"investigation_id": investigation_id},
            )

            workflow = InvestigationWorkflow()

            async for update in workflow.stream(
                incident_title=incident_title,
                incident_description=incident_description,
                logs=formatted_logs,
                historical_context=historical_context,
            ):
                for node_name, node_output in update.items():
                    collected_state.update(node_output)

                    yield send_event(
                        "progress",
                        {
                            "investigation_id": investigation_id,
                            "node": node_name,
                            "status": "completed",
                        },
                    )

            ai_result = collected_state["rca"]
            remediation_result = collected_state.get("remediation")
            routing_decision = collected_state["routing_decision"]
            review_reason = collected_state.get("review_reason")

            record = stream_db.query(Investigation).filter(
                Investigation.id == investigation_id
            ).first()

            if record is None:
                raise RuntimeError("Investigation record not found")

            record.root_cause = ai_result.root_cause
            record.summary = ai_result.summary
            record.confidence_score = ai_result.confidence_score
            record.findings = [
                finding.model_dump() for finding in ai_result.findings
            ]
            record.recommendations = [
                item.model_dump() for item in ai_result.recommendations
            ]

            if (
                routing_decision == "generate_remediation"
                and remediation_result is not None
            ):
                record.remediation_summary = remediation_result.summary
                record.remediation_actions = [
                    action.model_dump()
                    for action in remediation_result.actions
                ]
                record.safety_notes = remediation_result.safety_notes
                record.requires_human_approval = True
            else:
                record.remediation_summary = None
                record.remediation_actions = None
                record.safety_notes = None
                record.requires_human_approval = False
                record.review_reason = review_reason

            record.status = "completed"
            record.completed_at = datetime.now(timezone.utc)
            stream_db.commit()

            yield send_event(
                "completed",
                {
                    "investigation_id": investigation_id,
                    "status": "completed",
                    "routing_decision": routing_decision,
                },
            )

        except Exception:
            logger.exception(
                "Streaming investigation failed for incident %s",
                incident_id,
            )
            stream_db.rollback()

            try:
                record = stream_db.query(Investigation).filter(
                    Investigation.id == investigation_id
                ).first()

                if record is not None:
                    record.status = "failed"
                    record.completed_at = datetime.now(timezone.utc)
                    stream_db.commit()
            except SQLAlchemyError:
                stream_db.rollback()
                logger.exception("Failed to persist streaming failure status")

            yield send_event(
                "failed",
                {
                    "investigation_id": investigation_id,
                    "message": "Investigation failed. Please try again later.",
                },
            )
        finally:
            stream_db.close()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

@router.get(
    "/incidents/{incident_id}/investigations",
    response_model=list[InvestigationResponse]
)
def get_incident_investigations(
    incident_id: int,
    db: Session = Depends(get_db)
):
    # Verify that the incident exists
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found"
        )

    # Fetch investigation history, newest first
    investigations = db.query(Investigation).filter(
        Investigation.incident_id == incident_id
    ).order_by(
        Investigation.created_at.desc()
    ).all()

    return investigations

@router.get(
    "/investigations/{investigation_id}",
    response_model=InvestigationResponse
)
def get_investigation(
    investigation_id: int,
    db: Session = Depends(get_db)
):
    investigation = db.query(Investigation).filter(
        Investigation.id == investigation_id
    ).first()

    if not investigation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found"
        )

    return investigation

ALLOWED_STATUS_TRANSITIONS = {
    "open": {"investigating", "closed"},
    "investigating": {"resolved", "open"},
    "resolved": {"open", "closed"},
    "closed": set(),
}


@router.patch(
    "/incidents/{incident_id}/status",
    response_model=IncidentResponse
)
def update_incident_status(
    incident_id: int,
    status_data: IncidentStatusUpdate,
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

    allowed_statuses = ALLOWED_STATUS_TRANSITIONS[incident.status]

    if status_data.status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot transition incident from "
                f"'{incident.status}' to '{status_data.status}'"
            )
        )

    incident.status = status_data.status

    try:
        db.commit()
        db.refresh(incident)

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to update incident status")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update incident status"
        ) from exc

    return incident


def get_pending_remediation_investigation(
    investigation_id: int,
    db: Session,
):
    investigation = db.query(Investigation).filter(
        Investigation.id == investigation_id
    ).first()

    if not investigation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found",
        )

    if investigation.status != "completed" or not investigation.remediation_summary:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No completed remediation plan is available",
        )

    if investigation.remediation_approval_status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Remediation plan has already been "
                f"{investigation.remediation_approval_status}"
            ),
        )

    return investigation


@router.post(
    "/investigations/{investigation_id}/approve-remediation",
    response_model=InvestigationResponse,
)
def approve_remediation(
    investigation_id: int,
    db: Session = Depends(get_db),
):
    investigation = get_pending_remediation_investigation(
        investigation_id,
        db,
    )

    investigation.remediation_approval_status = "approved"
    investigation.remediation_approved_at = datetime.now(timezone.utc)
    investigation.remediation_rejection_reason = None

    try:
        db.commit()
        db.refresh(investigation)

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to approve remediation plan")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to approve remediation plan",
        ) from exc

    return investigation


@router.post(
    "/investigations/{investigation_id}/reject-remediation",
    response_model=InvestigationResponse,
)
def reject_remediation(
    investigation_id: int,
    rejection_data: RemediationRejectionRequest,
    db: Session = Depends(get_db),
):
    investigation = get_pending_remediation_investigation(
        investigation_id,
        db,
    )

    investigation.remediation_approval_status = "rejected"
    investigation.remediation_approved_at = None
    investigation.remediation_rejection_reason = (
        rejection_data.rejection_reason
    )

    try:
        db.commit()
        db.refresh(investigation)

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to reject remediation plan")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reject remediation plan",
        ) from exc

    return investigation
