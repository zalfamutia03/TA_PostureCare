
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock
from uuid import uuid4, UUID
from time import monotonic, sleep

from fastapi.testclient import TestClient
from sqlalchemy import select, delete, func, text

from app.main import app
from app.database import SessionLocal
from app.models import (
    MonitoringSession,
    PostureSummary,
    WarningSummary,
    AIRecommendation,
)
from app.services import ai_recommendation_service


def test_concurrent_recommendation(monkeypatch):
    device_id = uuid4()
    headers = {"X-Device-ID": str(device_id)}

    generation_started = Event()
    release_generation = Event()
    second_ready = Event()

    session_id = None
    second_pid = {}

    def fake_generate(prompt):
        generation_started.set()

        if not release_generation.wait(timeout=15):
            raise TimeoutError("Test synchronization timeout")

        return "Rekomendasi pengujian konkurensi."

    mock_gemini = Mock(side_effect=fake_generate)

    monkeypatch.setattr(
        ai_recommendation_service,
        "generate_recommendation",
        mock_gemini,
    )

    def request_recommendation(second=False):
        with SessionLocal() as db:
            db.execute(
                text("SET LOCAL lock_timeout = '20s'")
            )

            if second:
                second_pid["value"] = db.execute(
                    text("SELECT pg_backend_pid()")
                ).scalar_one()

                second_ready.set()

            result = (
                ai_recommendation_service
                .get_or_create_recommendation(
                    db=db,
                    session_id=session_id,
                    device_id=UUID(str(device_id)),
                )
            )

            return result.model_dump(mode="json")

    try:
        # Buat sesi simulasi dengan transaksi nyata.
        with TestClient(app) as api:
            created = api.post(
                "/sessions",
                json={"device_id": str(device_id)},
            )

            assert created.status_code == 201
            session_id = created.json()["id"]

            saved = api.put(
                f"/sessions/{session_id}/postures",
                headers=headers,
                json=[
                    {
                        "posture_type": "tegak",
                        "total_duration_seconds": 60,
                    },
                    {
                        "posture_type": "membungkuk_ke_depan",
                        "total_duration_seconds": 20,
                    },
                ],
            )

            assert saved.status_code == 200

            ended = api.patch(
                f"/sessions/{session_id}/end",
                headers=headers,
                json={
                    "monitoring_seconds": 100,
                    "break_seconds": 20,
                    "break_count": 1,
                },
            )

            assert ended.status_code == 200

        # Jalankan dua permintaan dengan koneksi terpisah.
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                request_recommendation
            )

            try:
                assert generation_started.wait(timeout=5)

                second = executor.submit(
                    request_recommendation,
                    True,
                )

                assert second_ready.wait(timeout=5)

                # Pastikan permintaan kedua benar-benar
                # menunggu lock PostgreSQL.
                deadline = monotonic() + 5
                blocked = False

                with SessionLocal() as observer:
                    while monotonic() < deadline:
                        blocked = observer.execute(
                            text(
                                "SELECT cardinality("
                                "pg_blocking_pids(:pid)"
                                ") > 0"
                            ),
                            {"pid": second_pid["value"]},
                        ).scalar_one()

                        if blocked:
                            break

                        sleep(0.05)

                assert blocked, (
                    "Second request did not wait for lock"
                )

                assert not second.done()
                assert mock_gemini.call_count == 1

            finally:
                release_generation.set()

            first_result = first.result(timeout=25)
            second_result = second.result(timeout=25)

        # Kedua permintaan memperoleh hasil yang sama.
        assert first_result == second_result

        # Gemini hanya dipanggil satu kali.
        mock_gemini.assert_called_once()

        # Database hanya menyimpan satu rekomendasi.
        with SessionLocal() as db:
            count = db.execute(
                select(func.count(AIRecommendation.id))
                .where(
                    AIRecommendation.session_id
                    == session_id
                )
            ).scalar_one()

            assert count == 1

        print("\nPostgreSQL row lock: PASS")
        print("Concurrent requests: 2")
        print("Gemini calls:", mock_gemini.call_count)
        print("Stored recommendations:", count)
        print("Identical responses: PASS")

    finally:
        release_generation.set()

        # Hapus hanya data sesi simulasi pengujian.
        if session_id is not None:
            with SessionLocal() as db:
                for model in (
                    AIRecommendation,
                    WarningSummary,
                    PostureSummary,
                ):
                    db.execute(
                        delete(model).where(
                            model.session_id == session_id
                        )
                    )

                db.execute(
                    delete(MonitoringSession).where(
                        MonitoringSession.id == session_id,
                        MonitoringSession.device_id
                        == str(device_id),
                    )
                )

                db.commit()
