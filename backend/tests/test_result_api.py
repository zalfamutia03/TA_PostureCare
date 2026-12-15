
from uuid import uuid4
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.database import engine, get_db
from app.models import AIRecommendation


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


def create_session(api):
    device_id = str(uuid4())

    response = api.post(
        "/sessions",
        json={"device_id": device_id},
    )

    assert response.status_code == 201

    return response.json()["id"], {
        "X-Device-ID": device_id
    }


def save_postures(api, session_id, headers):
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
                "total_duration_seconds": 10,
            },
            {
                "posture_type": "condong_ke_kiri",
                "total_duration_seconds": 7,
            },
            {
                "posture_type": "condong_ke_kanan",
                "total_duration_seconds": 3,
            },
        ],
    )

    assert response.status_code == 200


def save_warnings(api, session_id, headers):
    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=[
            {
                "posture_type": "membungkuk_ke_depan",
                "warning_count": 3,
            },
            {
                "posture_type": "condong_ke_kiri",
                "warning_count": 2,
            },
            {
                "posture_type": "condong_ke_kanan",
                "warning_count": 1,
            },
        ],
    )

    assert response.status_code == 200


def end_session(api, session_id, headers):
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


# 1. Hasil analisis lengkap
def test_monitoring_result_success(client):
    api, _ = client
    session_id, headers = create_session(api)

    save_postures(api, session_id, headers)
    save_warnings(api, session_id, headers)
    end_session(api, session_id, headers)

    response = api.get(
        f"/sessions/{session_id}/results",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["session"]["id"] == session_id
    assert data["session"]["monitoring_seconds"] == 100
    assert data["session"]["break_seconds"] == 20
    assert data["session"]["break_count"] == 2

    assert len(data["posture_summaries"]) == 4
    assert len(data["warning_summaries"]) == 3

    assert data["total_posture_seconds"] == 80
    assert data["unclassified_seconds"] == 20

    assert data["good_posture_seconds"] == 60
    assert data["bad_posture_seconds"] == 20

    assert data["good_posture_percentage"] == 75
    assert data["bad_posture_percentage"] == 25

    assert (
        data["dominant_bad_posture"]
        == "membungkuk_ke_depan"
    )

    assert data["dominant_bad_posture_seconds"] == 10
    assert data["total_warning_count"] == 6

    assert data["posture_data_available"] is True
    assert data["ai_recommendation"] is None


# 2. Sesi tanpa data klasifikasi
def test_result_without_postures(client):
    api, _ = client
    session_id, headers = create_session(api)

    end_session(api, session_id, headers)

    response = api.get(
        f"/sessions/{session_id}/results",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["posture_summaries"] == []
    assert data["warning_summaries"] == []
    assert data["total_posture_seconds"] == 0
    assert data["unclassified_seconds"] == 100
    assert data["good_posture_percentage"] is None
    assert data["bad_posture_percentage"] is None
    assert data["dominant_bad_posture"] is None
    assert data["dominant_bad_posture_seconds"] == 0
    assert data["total_warning_count"] == 0
    assert data["posture_data_available"] is False


# 3. Seluruh postur terklasifikasi adalah tegak
def test_result_all_good_posture(client):
    api, _ = client
    session_id, headers = create_session(api)

    saved = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=[
            {
                "posture_type": "tegak",
                "total_duration_seconds": 100,
            }
        ],
    )

    assert saved.status_code == 200

    end_session(api, session_id, headers)

    response = api.get(
        f"/sessions/{session_id}/results",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["good_posture_percentage"] == 100
    assert data["bad_posture_percentage"] == 0
    assert data["dominant_bad_posture"] is None
    assert data["dominant_bad_posture_seconds"] == 0
    assert data["unclassified_seconds"] == 0


# 4. Sesi belum selesai
def test_result_session_not_ended(client):
    api, _ = client
    session_id, headers = create_session(api)

    response = api.get(
        f"/sessions/{session_id}/results",
        headers=headers,
    )

    assert response.status_code == 409


# 5. Sesi milik perangkat lain
def test_result_wrong_device(client):
    api, _ = client
    session_id, headers = create_session(api)

    end_session(api, session_id, headers)

    response = api.get(
        f"/sessions/{session_id}/results",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 404


# 6. Sesi tidak ditemukan
def test_result_session_not_found(client):
    api, _ = client

    response = api.get(
        "/sessions/-1/results",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 404


# 7. Header device tidak tersedia
def test_result_missing_device_id(client):
    api, _ = client
    session_id, _ = create_session(api)

    response = api.get(
        f"/sessions/{session_id}/results"
    )

    assert response.status_code == 422


# 8. Device ID tidak valid
def test_result_invalid_device_id(client):
    api, _ = client
    session_id, _ = create_session(api)

    response = api.get(
        f"/sessions/{session_id}/results",
        headers={"X-Device-ID": "invalid"},
    )

    assert response.status_code == 422


# 9. Rekomendasi yang tersimpan dapat ditampilkan
def test_result_with_recommendation(client):
    api, db = client
    session_id, headers = create_session(api)

    end_session(api, session_id, headers)

    recommendation = AIRecommendation(
        session_id=session_id,
        recommendation="Rekomendasi simulasi pengujian.",
        created_at=datetime.now(timezone.utc),
    )

    db.add(recommendation)
    db.commit()

    response = api.get(
        f"/sessions/{session_id}/results",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["ai_recommendation"] is not None

    assert (
        data["ai_recommendation"]["recommendation"]
        == "Rekomendasi simulasi pengujian."
    )

    assert (
        data["ai_recommendation"]["session_id"]
        == session_id
    )
