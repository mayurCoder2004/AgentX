from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.investigation import Investigation


class InvestigationMemoryService:

    def retrieve_recent_investigations(
        self,
        db: Session,
        application_id: int,
        exclude_incident_id: int,
        limit: int = 5,
    ) -> list[dict]:

        results = (
            db.query(Investigation, Incident)
            .join(
                Incident,
                Investigation.incident_id == Incident.id,
            )
            .filter(
                Incident.application_id == application_id,
                Incident.id != exclude_incident_id,
                Investigation.status == "completed",
                Investigation.root_cause.isnot(None),
            )
            .order_by(
                Investigation.completed_at.desc(),
            )
            .limit(limit)
            .all()
        )

        historical_context = []

        for investigation, incident in results:
            historical_context.append(
                {
                    "incident_title": incident.title,
                    "incident_description": incident.description,
                    "incident_severity": incident.severity,
                    "root_cause": investigation.root_cause,
                    "summary": investigation.summary,
                    "confidence_score": investigation.confidence_score,
                    "findings": investigation.findings or [],
                    "recommendations": investigation.recommendations or [],
                }
            )

        return historical_context
