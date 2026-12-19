
import json
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MonitoringSession, AIRecommendation
from app.schemas.ai_recommendation import AIRecommendationResponse
from app.schemas.monitoring_result import MonitoringResultResponse

from app.services.monitoring_service import SessionNotFoundError
from app.services.result_service import (
    get_monitoring_result,
    SessionNotEndedError,
)
from app.services.gemini_service import generate_recommendation


class InsufficientPostureDataError(Exception):
    pass


def build_recommendation_prompt(
    result: MonitoringResultResponse,
) -> str:

    data = {
        "durasi_monitoring_detik": (
            result.session.monitoring_seconds
        ),
        "durasi_postur_terklasifikasi_detik": (
            result.total_posture_seconds
        ),
        "durasi_tidak_terklasifikasi_detik": (
            result.unclassified_seconds
        ),
        "durasi_istirahat_detik": (
            result.session.break_seconds
        ),
        "frekuensi_istirahat": (
            result.session.break_count
        ),
        "persentase_postur_baik": (
            result.good_posture_percentage
        ),
        "persentase_postur_buruk": (
            result.bad_posture_percentage
        ),
        "postur_buruk_dominan": (
            result.dominant_bad_posture.value
            if result.dominant_bad_posture is not None
            else None
        ),
        "durasi_postur_buruk_dominan_detik": (
            result.dominant_bad_posture_seconds
        ),
        "total_peringatan": (
            result.total_warning_count
        ),
        "rekap_postur": [
            {
                "kategori": item.posture_type,
                "durasi_detik": item.total_duration_seconds,
                "persentase": round(
                    item.total_duration_seconds
                    / result.total_posture_seconds * 100,
                    2,
                ),
            }
            for item in result.posture_summaries
        ] if result.total_posture_seconds > 0 else [],
        "rekap_peringatan": [
            {
                "kategori": item.posture_type,
                "jumlah": item.warning_count,
            }
            for item in result.warning_summaries
        ],
    }

    monitoring_data = json.dumps(
        data,
        ensure_ascii=False,
        indent=2,
    )

    return f"""
Anda adalah asisten rekomendasi ergonomi PostureCare.

Berikan rekomendasi berdasarkan data hasil monitoring
postur duduk berikut:

{monitoring_data}

Ketentuan:
1. Gunakan bahasa Indonesia yang jelas dan ramah.
2. Berikan evaluasi singkat terhadap hasil monitoring.
3. Apresiasi kebiasaan postur yang sudah baik.
4. Prioritaskan perbaikan postur buruk yang dominan.
5. Pertimbangkan jumlah peringatan dan waktu istirahat.
6. Berikan dua sampai empat saran praktis.
7. Jangan mengarang data atau hasil pengukuran.
8. Jangan menganggap durasi tidak terklasifikasi
   sebagai postur buruk.
9. Persentase postur dihitung berdasarkan durasi
   postur yang berhasil diklasifikasikan.
10. Jangan memberikan diagnosis medis.
11. Jika data terbatas, jelaskan keterbatasannya.
12. Gunakan maksimal 180 kata.
13. Gunakan teks biasa tanpa tabel atau heading Markdown.

Rekomendasi harus relevan dengan hasil monitoring
pengguna, bukan sekadar saran ergonomi umum.
""".strip()


def get_or_create_recommendation(
    db: Session,
    session_id: int,
    device_id: UUID,
) -> AIRecommendationResponse:

    try:
        # Lock sesi untuk mencegah generasi bersamaan.
        session = db.execute(
            select(MonitoringSession)
            .where(
                MonitoringSession.id == session_id,
                MonitoringSession.device_id == str(device_id),
            )
            .with_for_update()
        ).scalar_one_or_none()

        if session is None:
            raise SessionNotFoundError(
                "Monitoring session not found"
            )

        if session.ended_at is None:
            raise SessionNotEndedError(
                "Monitoring session has not ended"
            )

        # Gunakan hasil monitoring yang sudah tersedia.
        result = get_monitoring_result(
            db=db,
            session_id=session_id,
            device_id=device_id,
        )

        # Jangan memanggil Gemini jika sudah tersimpan.
        if result.ai_recommendation is not None:
            existing = result.ai_recommendation
            db.commit()
            return existing

        # Jangan menghasilkan rekomendasi tanpa data postur.
        if not result.posture_data_available:
            raise InsufficientPostureDataError(
                "Insufficient posture data"
            )

        prompt = build_recommendation_prompt(result)

        recommendation_text = generate_recommendation(
            prompt
        )

        recommendation = AIRecommendation(
            session_id=session_id,
            recommendation=recommendation_text,
            created_at=datetime.now(timezone.utc),
        )

        db.add(recommendation)
        db.flush()

        response = AIRecommendationResponse.model_validate(
            recommendation
        )

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise
