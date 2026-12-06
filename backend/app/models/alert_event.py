from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
)

from app.db.database import Base


class AlertEvent(Base):
    __tablename__ = "alert_events"

    __table_args__ = (
        UniqueConstraint(
            "source",
            "fingerprint",
            name="uq_alert_events_source_fingerprint",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String(50), nullable=False)
    fingerprint = Column(String(255), nullable=False)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    status = Column(String(20), nullable=False, default="firing")

    first_received_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    last_received_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
