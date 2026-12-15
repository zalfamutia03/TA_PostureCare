
from datetime import datetime

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Identity,
    CheckConstraint,
    Index,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MonitoringSession(Base):
    __tablename__ = "monitoring_sessions"

    id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True,
    )

    device_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    monitoring_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
    )

    break_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
    )

    break_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
    )

    __table_args__ = (
        CheckConstraint(
            "monitoring_seconds >= 0",
            name="chk_monitoring_seconds",
        ),
        CheckConstraint(
            "break_seconds >= 0",
            name="chk_break_seconds",
        ),
        CheckConstraint(
            "break_count >= 0",
            name="chk_break_count",
        ),
        CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at",
            name="chk_session_time",
        ),
        Index(
            "idx_sessions_device_started",
            "device_id",
            "started_at",
        ),
    )
