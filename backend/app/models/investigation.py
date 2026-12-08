from sqlalchemy import (
    Column,
    Boolean,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    func,
    CheckConstraint,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


class Investigation(Base):
    __tablename__ = "investigations"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="ck_investigations_status"
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 100)",
            name="ck_investigations_confidence_range"
        ),
        CheckConstraint(
            "remediation_approval_status IN ('pending', 'approved', 'rejected')",
            name="ck_investigations_remediation_approval_status"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    status = Column(
        String(30),
        nullable=False,
        default="pending"
    )

    root_cause = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    review_reason = Column(Text, nullable=True)
    confidence_score = Column(Integer, nullable=True)

    findings = Column(JSON, nullable=True)
    recommendations = Column(JSON, nullable=True)

    remediation_summary = Column(Text, nullable=True)
    remediation_actions = Column(JSON, nullable=True)
    safety_notes = Column(JSON, nullable=True)

    requires_human_approval = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    remediation_approval_status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    remediation_approved_at = Column(DateTime(timezone=True), nullable=True)
    remediation_rejection_reason = Column(Text, nullable=True)

    started_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    incident = relationship(
        "Incident",
        back_populates="investigations"
    )
