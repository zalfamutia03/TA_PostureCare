
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.models import MonitoringSession, PostureSummary
from app.schemas import PostureSummaryCreate

from app.services.monitoring_service import (
    SessionNotFoundError,
    SessionAlreadyEndedError,
)


class DuplicatePostureError(Exception):
    pass


def save_posture_summaries(
    db: Session,
    session_id: int,
    device_id: UUID,
    data: list[PostureSummaryCreate],
) -> list[PostureSummary]:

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

        posture_types = [
            item.posture_type.value for item in data
        ]

        if len(posture_types) != len(set(posture_types)):
            raise DuplicatePostureError(
                "Duplicate posture categories"
            )

        # Mengganti rekap sebelumnya dengan rekap terbaru
        db.execute(
            delete(PostureSummary).where(
                PostureSummary.session_id == session_id
            )
        )

        summaries = []

        for item in data:
            summary = PostureSummary(
                session_id=session_id,
                posture_type=item.posture_type.value,
                total_duration_seconds=item.total_duration_seconds,
            )

            db.add(summary)
            summaries.append(summary)

        db.flush()

        for summary in summaries:
            db.refresh(summary)

        db.commit()

        return summaries

    except (
        SQLAlchemyError,
        SessionNotFoundError,
        SessionAlreadyEndedError,
        DuplicatePostureError,
    ):
        db.rollback()
        raise
