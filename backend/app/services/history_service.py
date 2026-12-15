
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import MonitoringSession, PostureSummary

from app.schemas.common import PostureType
from app.schemas.monitoring_session import MonitoringSessionResponse
from app.schemas.monitoring_history import (
    MonitoringHistoryItem,
    MonitoringHistoryResponse,
)


def get_monitoring_history(
    db: Session,
    device_id: UUID,
    page: int = 1,
    page_size: int = 8,
) -> MonitoringHistoryResponse:

    filters = (
        MonitoringSession.device_id == str(device_id),
        MonitoringSession.ended_at.is_not(None),
    )

    # Menghitung jumlah sesi milik perangkat
    total = db.execute(
        select(func.count(MonitoringSession.id))
        .where(*filters)
    ).scalar_one()

    # Mengambil sesi sesuai halaman
    sessions = db.execute(
        select(MonitoringSession)
        .where(*filters)
        .order_by(
            MonitoringSession.started_at.desc(),
            MonitoringSession.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()

    session_ids = [session.id for session in sessions]

    posture_map = {
        session_id: []
        for session_id in session_ids
    }

    # Mengambil seluruh rekap postur dalam satu query
    if session_ids:
        postures = db.execute(
            select(PostureSummary).where(
                PostureSummary.session_id.in_(session_ids)
            )
        ).scalars().all()

        for posture in postures:
            posture_map[posture.session_id].append(posture)

    items = []

    for session in sessions:
        postures = posture_map[session.id]

        total_seconds = sum(
            item.total_duration_seconds
            for item in postures
        )

        good_seconds = sum(
            item.total_duration_seconds
            for item in postures
            if item.posture_type == PostureType.TEGAK.value
        )

        good_percentage = (
            round(good_seconds / total_seconds * 100, 2)
            if total_seconds > 0
            else None
        )

        bad_postures = [
            item for item in postures
            if item.posture_type != PostureType.TEGAK.value
            and item.total_duration_seconds > 0
        ]

        dominant = max(
            bad_postures,
            key=lambda item: (
                item.total_duration_seconds,
                item.posture_type,
            ),
            default=None,
        )

        items.append(
            MonitoringHistoryItem(
                session=MonitoringSessionResponse.model_validate(
                    session
                ),
                good_posture_percentage=good_percentage,
                dominant_bad_posture=(
                    PostureType(dominant.posture_type)
                    if dominant is not None
                    else None
                ),
                dominant_bad_posture_seconds=(
                    dominant.total_duration_seconds
                    if dominant is not None
                    else 0
                ),
                posture_data_available=total_seconds > 0,
            )
        )

    total_pages = (
        (total + page_size - 1) // page_size
    )

    return MonitoringHistoryResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
