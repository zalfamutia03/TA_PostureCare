
import json
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.main import app
from app.database import engine, get_db
from app.models import AIRecommendation
from app.services import ai_recommendation_service
from app.services.gemini_service import (
    GeminiConfigurationError,
    GeminiGenerationError,
    GeminiRateLimitError,
    GeminiTimeoutError,
)


MOCK_RECOMMENDATION = (
    "Pertahankan postur duduk tegak dan "
    "lakukan peregangan secara berkala."
)


@pytest.fixture
def client():
    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client, db

    finally:
        app.dependency_overrides.pop(get_db, None)
        db.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def mock_gemini(monkeypatch):
    mock = Mock(return_value=MOCK_RECOMMENDATION)

    monkeypatch.setattr(
        ai_recommendation_service,
        "generate_recommendation",
        mock,
    )

    return mock


def prepare_session(
    api,
    with_postures=True,
    ended=True,
):
    device_id = str(uuid4())
    headers = {"X-Device-ID": device_id}

    response = api.post(
        "/sessions",
        json={"device_id": device_id},
    )

    assert response.status_code == 201

    session_id = response.json()["id"]

    if with_postures:
        response = api.put(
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

        assert response.status_code == 200

        response = api.put(
            f"/sessions/{session_id}/warnings",
            headers=headers,
            json=[
                {
                    "posture_type": "membungkuk_ke_depan",
                    "warning_count": 3,
                },
            ],
        )

        assert response.status_code == 200

    if ended:
        response = api.patch(
            f"/sessions/{session_id}/end",
            headers=headers,
            json={
                "monitoring_seconds": 100,
                "break_seconds": 20,
                "break_count": 2,
            },
        )

        assert response.status_code == 200

    return session_id, headers


def count_recommendations(db, session_id):
    return db.execute(
        select(func.count(AIRecommendation.id))
        .where(
            AIRecommendation.session_id == session_id
        )
    ).scalar_one()


# 1. Generasi rekomendasi berhasil
def test_generate_recommendation_success(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] > 0
    assert data["session_id"] == session_id
    assert data["recommendation"] == MOCK_RECOMMENDATION
    assert data["created_at"].endswith("Z")

    mock_gemini.assert_called_once()


# 2. Rekomendasi tersimpan di database
def test_recommendation_saved_to_database(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 200

    saved = db.execute(
        select(AIRecommendation).where(
            AIRecommendation.session_id == session_id
        )
    ).scalar_one()

    assert saved.id == response.json()["id"]
    assert saved.recommendation == MOCK_RECOMMENDATION
    assert saved.created_at is not None
    assert count_recommendations(db, session_id) == 1


# 3. Rekomendasi tidak dibuat dua kali
def test_recommendation_not_generated_twice(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    first = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    second = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()

    assert count_recommendations(db, session_id) == 1

    mock_gemini.assert_called_once()


# 4. Rekomendasi tersedia pada hasil monitoring
def test_recommendation_available_in_result(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    generated = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    result = api.get(
        f"/sessions/{session_id}/results",
        headers=headers,
    )

    assert generated.status_code == 200
    assert result.status_code == 200

    assert (
        result.json()["ai_recommendation"]
        == generated.json()
    )

    mock_gemini.assert_called_once()


# 5. Sesi tidak ditemukan
def test_recommendation_session_not_found(
    client, mock_gemini
):
    api, db = client

    response = api.post(
        "/sessions/2147483647/recommendation",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 404

    mock_gemini.assert_not_called()


# 6. Identitas perangkat tidak sesuai
def test_recommendation_wrong_device(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 404
    assert count_recommendations(db, session_id) == 0

    mock_gemini.assert_not_called()


# 7. Sesi belum selesai
def test_recommendation_session_not_ended(
    client, mock_gemini
):
    api, db = client

    session_id, headers = prepare_session(
        api, ended=False
    )

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 409
    assert count_recommendations(db, session_id) == 0

    mock_gemini.assert_not_called()


# 8. Tidak ada data postur
def test_recommendation_without_posture_data(
    client, mock_gemini
):
    api, db = client

    session_id, headers = prepare_session(
        api, with_postures=False
    )

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 422

    assert response.json()["detail"] == (
        "Insufficient posture data"
    )

    assert count_recommendations(db, session_id) == 0

    mock_gemini.assert_not_called()


# 9. Header identitas perangkat tidak tersedia
def test_recommendation_missing_device_id(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    response = api.post(
        f"/sessions/{session_id}/recommendation"
    )

    assert response.status_code == 422

    mock_gemini.assert_not_called()


# 10. Identitas perangkat tidak valid
def test_recommendation_invalid_device_id(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers={"X-Device-ID": "invalid-device"},
    )

    assert response.status_code == 422

    mock_gemini.assert_not_called()


# 11. Konfigurasi Gemini tidak tersedia
def test_recommendation_configuration_error(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    mock_gemini.side_effect = GeminiConfigurationError(
        "API key is not configured"
    )

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "AI recommendation service is unavailable"
    )

    assert count_recommendations(db, session_id) == 0

    mock_gemini.assert_called_once()


# 12. Kegagalan generasi Gemini
def test_recommendation_generation_error(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    mock_gemini.side_effect = GeminiGenerationError(
        "Generation failed"
    )

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "Failed to generate AI recommendation"
    )

    assert count_recommendations(db, session_id) == 0

    mock_gemini.assert_called_once()


# 13. Percobaan ulang setelah kegagalan
def test_recommendation_retry_after_failure(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    mock_gemini.side_effect = [
        GeminiGenerationError("Generation failed"),
        MOCK_RECOMMENDATION,
    ]

    first = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert first.status_code == 502
    assert count_recommendations(db, session_id) == 0

    second = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert second.status_code == 200

    assert second.json()["recommendation"] == (
        MOCK_RECOMMENDATION
    )

    assert count_recommendations(db, session_id) == 1
    assert mock_gemini.call_count == 2


# 14. Validasi isi prompt rekomendasi
def test_recommendation_prompt_content(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 200

    mock_gemini.assert_called_once()

    prompt = mock_gemini.call_args.args[0]

    json_start = prompt.index("{")

    data, _ = json.JSONDecoder().raw_decode(
        prompt[json_start:]
    )

    assert data["durasi_monitoring_detik"] == 100
    assert data["durasi_postur_terklasifikasi_detik"] == 80
    assert data["durasi_tidak_terklasifikasi_detik"] == 20
    assert data["durasi_istirahat_detik"] == 20
    assert data["frekuensi_istirahat"] == 2
    assert data["persentase_postur_baik"] == 75.0
    assert data["persentase_postur_buruk"] == 25.0

    assert data["postur_buruk_dominan"] == (
        "membungkuk_ke_depan"
    )

    assert (
        data["durasi_postur_buruk_dominan_detik"] == 20
    )

    assert data["total_peringatan"] == 3

    postures = {
        item["kategori"]: item
        for item in data["rekap_postur"]
    }

    assert len(postures) == 2

    assert postures["tegak"]["durasi_detik"] == 60
    assert postures["tegak"]["persentase"] == 75.0

    assert (
        postures["membungkuk_ke_depan"]["durasi_detik"]
        == 20
    )

    assert (
        postures["membungkuk_ke_depan"]["persentase"]
        == 25.0
    )

    assert data["rekap_peringatan"] == [
        {
            "kategori": "membungkuk_ke_depan",
            "jumlah": 3,
        }
    ]

    assert headers["X-Device-ID"] not in prompt
    assert "device_id" not in data
    assert "session_id" not in data

    assert "diagnosis medis" in prompt
    assert "maksimal 180 kata" in prompt


# 15. Penanganan rate limit Gemini
def test_recommendation_rate_limit(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    mock_gemini.side_effect = GeminiRateLimitError(
        "Gemini API rate limit exceeded"
    )

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 429

    assert response.json()["detail"] == (
        "AI recommendation rate limit exceeded"
    )

    assert count_recommendations(db, session_id) == 0

    mock_gemini.assert_called_once()


# 16. Penanganan timeout Gemini
def test_recommendation_timeout(
    client, mock_gemini
):
    api, db = client
    session_id, headers = prepare_session(api)

    mock_gemini.side_effect = GeminiTimeoutError(
        "Gemini API request timed out"
    )

    response = api.post(
        f"/sessions/{session_id}/recommendation",
        headers=headers,
    )

    assert response.status_code == 504

    assert response.json()["detail"] == (
        "AI recommendation request timed out"
    )

    assert count_recommendations(db, session_id) == 0

    mock_gemini.assert_called_once()
