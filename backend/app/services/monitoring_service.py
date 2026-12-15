
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.models import MonitoringSession, PostureSummary

from app.schemas import (
    MonitoringSessionCreate,
    MonitoringSessionEnd,
)


class SessionNotFoundError(Exception):
    pass


class SessionAlreadyEndedError(Exception):
    pass


class InvalidPostureDurationError(Exception):
    pass


def create_monitoring_session(
    db: Session,
    data: MonitoringSessionCreate,
) -> MonitoringSession:

    session = MonitoringSession(
        device_id=str(data.device_id),
        started_at=datetime.now(timezone.utc),
        ended_at=None,
        monitoring_seconds=0,
        break_seconds=0,
        break_count=0,
    )

    try:
        db.add(session)
        db.flush()
        db.refresh(session)
        db.commit()

        return session

    except SQLAlchemyError:
        db.rollback()
        raise


def end_monitoring_session(
    db: Session,
    session_id: int,
    device_id: UUID,
    data: MonitoringSessionEnd,
) -> MonitoringSession:

    try:
        statement = (
            select(MonitoringSession)
            .where(
                MonitoringSession.id == session_id,
                MonitoringSession.device_id == str(device_id),
            )
            .with_for_update()
        )

        session = db.execute(statement).scalar_one_or_none()

        if session is None:
            raise SessionNotFoundError(
                "Monitoring session not found"
            )

        if session.ended_at is not None:
            raise SessionAlreadyEndedError(
                "Monitoring session has already ended"
            )

        # Menghitung total durasi seluruh kategori postur
        total_posture_duration = db.execute(
            select(
                func.coalesce(
                    func.sum(
                        PostureSummary.total_duration_seconds
                    ),
                    0,
                )
            ).where(
                PostureSummary.session_id == session_id
            )
        ).scalar_one()

        # Validasi terhadap durasi monitoring
        if total_posture_duration > data.monitoring_seconds:
            raise InvalidPostureDurationError(
                "Total posture duration exceeds monitoring duration"
            )

        session.ended_at = datetime.now(timezone.utc)
        session.monitoring_seconds = data.monitoring_seconds
        session.break_seconds = data.break_seconds
        session.break_count = data.break_count

        db.flush()
        db.refresh(session)
        db.commit()

        return session

    except (
        SQLAlchemyError,
        SessionNotFoundError,
        SessionAlreadyEndedError,
        InvalidPostureDurationError,
    ):
        db.rollback()
        raise
