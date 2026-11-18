from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    func,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


class Incident(Base):
    __tablename__ = "incidents"

    __table_args__ = (
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_incidents_severity"
        ),
        CheckConstraint(
            "status IN ('open', 'investigating', 'resolved', 'closed')",
            name="ck_incidents_status"
        ),
        Index("ix_incidents_application_created", "application_id", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)

    application_id = Column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    severity = Column(
        String(20),
        nullable=False,
        default="medium"
    )

    status = Column(
        String(30),
        nullable=False,
        default="open"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Parent application
    application = relationship(
        "Application",
        back_populates="incidents"
    )

    # Related logs
    log_entries = relationship(
        "LogEntry",
        back_populates="incident",
        cascade="all, delete-orphan"
    )

    # Related AI investigations
    investigations = relationship(
        "Investigation",
        back_populates="incident",
        cascade="all, delete-orphan"
    )
