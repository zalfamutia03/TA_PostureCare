
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    MonitoringSession,
    PostureSummary,
    WarningSummary,
    AIRecommendation,
)

from app.schemas.common import PostureType
from app.schemas.monitoring_session import MonitoringSessionResponse
from app.schemas.posture_summary import PostureSummaryResponse
from app.schemas.warning_summary import WarningSummaryResponse
from app.schemas.ai_recommendation import AIRecommendationResponse
from app.schemas.monitoring_result import MonitoringResultResponse

from app.services.monitoring_service import SessionNotFoundError


class SessionNotEndedError(Exception):
    pass


def get_monitoring_result(
    db: Session,
    session_id: int,
    device_id: UUID,
) -> MonitoringResultResponse:

    # 1. Mengambil sesi berdasarkan ID dan perangkat
    session = db.execute(
        select(MonitoringSession).where(
            MonitoringSession.id == session_id,
            MonitoringSession.device_id == str(device_id),
        )
    ).scalar_one_or_none()

    if session is None:
        raise SessionNotFoundError(
            "Monitoring session not found"
        )

    if session.ended_at is None:
        raise SessionNotEndedError(
            "Monitoring session has not ended"
        )

    # 2. Mengambil rekap durasi postur
    postures = db.execute(
        select(PostureSummary)
        .where(PostureSummary.session_id == session_id)
        .order_by(PostureSummary.id)
    ).scalars().all()

    # 3. Mengambil rekap warning
    warnings = db.execute(
        select(WarningSummary)
        .where(WarningSummary.session_id == session_id)
        .order_by(WarningSummary.id)
    ).scalars().all()

    # 4. Mengambil rekomendasi AI
    recommendation = db.execute(
        select(AIRecommendation).where(
            AIRecommendation.session_id == session_id
        )
    ).scalar_one_or_none()

    # 5. Menghitung durasi postur
    total_posture_seconds = sum(
        item.total_duration_seconds
        for item in postures
    )

    good_posture_seconds = sum(
        item.total_duration_seconds
        for item in postures
        if item.posture_type == PostureType.TEGAK.value
    )

    bad_posture_seconds = (
        total_posture_seconds - good_posture_seconds
    )

    unclassified_seconds = (
        session.monitoring_seconds - total_posture_seconds
    )

    # 6. Menghitung persentase postur
    if total_posture_seconds > 0:
        good_percentage = round(
            good_posture_seconds
            / total_posture_seconds * 100,
            2,
        )

        bad_percentage = round(
            100 - good_percentage,
            2,
        )

    else:
        good_percentage = None
        bad_percentage = None

    # 7. Menentukan postur buruk terlama
    bad_postures = [
        item for item in postures
        if item.posture_type != PostureType.TEGAK.value
        and item.total_duration_seconds > 0
    ]

    dominant_bad_posture = None
    dominant_bad_posture_seconds = 0

    if bad_postures:
        dominant = max(
            bad_postures,
            key=lambda item: (
                item.total_duration_seconds,
                item.posture_type,
            ),
        )

        dominant_bad_posture = PostureType(
            dominant.posture_type
        )

        dominant_bad_posture_seconds = (
            dominant.total_duration_seconds
        )

    # 8. Menghitung total warning
    total_warning_count = sum(
        item.warning_count
        for item in warnings
    )

    # 9. Mengembalikan hasil analisis
    return MonitoringResultResponse(
        session=MonitoringSessionResponse.model_validate(
            session
        ),

        posture_summaries=[
            PostureSummaryResponse.model_validate(item)
            for item in postures
        ],

        warning_summaries=[
            WarningSummaryResponse.model_validate(item)
            for item in warnings
        ],

        total_posture_seconds=total_posture_seconds,
        unclassified_seconds=unclassified_seconds,

        good_posture_seconds=good_posture_seconds,
        bad_posture_seconds=bad_posture_seconds,

        good_posture_percentage=good_percentage,
        bad_posture_percentage=bad_percentage,

        dominant_bad_posture=dominant_bad_posture,

        dominant_bad_posture_seconds=(
            dominant_bad_posture_seconds
        ),

        total_warning_count=total_warning_count,

        posture_data_available=(
            total_posture_seconds > 0
        ),

        ai_recommendation=(
            AIRecommendationResponse.model_validate(
                recommendation
            )
            if recommendation is not None
            else None
        ),
    )
