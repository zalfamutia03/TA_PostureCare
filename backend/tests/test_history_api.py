
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.database import engine, get_db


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


def create_session(api, device_id, ended=True):
    headers = {"X-Device-ID": device_id}

    response = api.post(
        "/sessions",
        json={"device_id": device_id},
    )

    assert response.status_code == 201

    session_id = response.json()["id"]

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

    return session_id


# 1. Riwayat monitoring berhasil ditampilkan
def test_history_success(client):
    api, _ = client
    device_id = str(uuid4())

    session_id = create_session(api, device_id)

    response = api.get(
        "/sessions",
        headers={"X-Device-ID": device_id},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["session"]["id"] == session_id


# 2. Riwayat antarperangkat terpisah
def test_history_device_isolation(client):
    api, _ = client

    device_a = str(uuid4())
    device_b = str(uuid4())

    session_a1 = create_session(api, device_a)
    session_a2 = create_session(api, device_a)
    session_b = create_session(api, device_b)

    response_a = api.get(
        "/sessions",
        headers={"X-Device-ID": device_a},
    )

    response_b = api.get(
        "/sessions",
        headers={"X-Device-ID": device_b},
    )

    assert response_a.status_code == 200
    assert response_b.status_code == 200

    ids_a = {
        item["session"]["id"]
        for item in response_a.json()["items"]
    }

    ids_b = {
        item["session"]["id"]
        for item in response_b.json()["items"]
    }

    assert ids_a == {session_a1, session_a2}
    assert ids_b == {session_b}


# 3. Sesi aktif tidak muncul dalam riwayat
def test_history_excludes_active_sessions(client):
    api, _ = client
    device_id = str(uuid4())

    ended_id = create_session(api, device_id)
    create_session(api, device_id, ended=False)

    response = api.get(
        "/sessions",
        headers={"X-Device-ID": device_id},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["session"]["id"] == ended_id


# 4. Riwayat kosong
def test_empty_history(client):
    api, _ = client

    response = api.get(
        "/sessions",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 0
    assert data["total_pages"] == 0


# 5. Pagination riwayat
def test_history_pagination(client):
    api, _ = client
    device_id = str(uuid4())

    for _ in range(5):
        create_session(api, device_id)

    response = api.get(
        "/sessions?page=2&page_size=2",
        headers={"X-Device-ID": device_id},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 5
    assert data["page"] == 2
    assert data["page_size"] == 2
    assert data["total_pages"] == 3
    assert len(data["items"]) == 2


# 6. Urutan riwayat terbaru
def test_history_order(client):
    api, _ = client
    device_id = str(uuid4())

    first = create_session(api, device_id)
    second = create_session(api, device_id)
    third = create_session(api, device_id)

    response = api.get(
        "/sessions",
        headers={"X-Device-ID": device_id},
    )

    assert response.status_code == 200

    ids = [
        item["session"]["id"]
        for item in response.json()["items"]
    ]

    assert ids == [third, second, first]


# 7. Parameter pagination tidak valid
def test_invalid_history_pagination(client):
    api, _ = client

    response = api.get(
        "/sessions?page=0&page_size=101",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 422


# 8. Header device tidak tersedia
def test_history_missing_device_id(client):
    api, _ = client

    response = api.get("/sessions")

    assert response.status_code == 422


# 9. Device ID tidak valid
def test_history_invalid_device_id(client):
    api, _ = client

    response = api.get(
        "/sessions",
        headers={"X-Device-ID": "invalid"},
    )

    assert response.status_code == 422


# 10. Detail riwayat berhasil ditampilkan
def test_history_detail_success(client):
    api, _ = client
    device_id = str(uuid4())

    session_id = create_session(api, device_id)

    response = api.get(
        f"/sessions/{session_id}",
        headers={"X-Device-ID": device_id},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["session"]["id"] == session_id
    assert data["session"]["monitoring_seconds"] == 100
    assert data["session"]["break_seconds"] == 20
    assert data["session"]["break_count"] == 2


# 11. Detail milik perangkat lain ditolak
def test_history_detail_wrong_device(client):
    api, _ = client

    session_id = create_session(api, str(uuid4()))

    response = api.get(
        f"/sessions/{session_id}",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 404


# 12. Detail sesi tidak ditemukan
def test_history_detail_not_found(client):
    api, _ = client

    response = api.get(
        "/sessions/-1",
        headers={"X-Device-ID": str(uuid4())},
    )

    assert response.status_code == 404


# 13. Detail sesi aktif ditolak
def test_history_detail_active_session(client):
    api, _ = client
    device_id = str(uuid4())

    session_id = create_session(
        api,
        device_id,
        ended=False,
    )

    response = api.get(
        f"/sessions/{session_id}",
        headers={"X-Device-ID": device_id},
    )

    assert response.status_code == 409


# 14. Konsistensi detail dengan hasil analisis
def test_history_detail_matches_result(client):
    api, _ = client
    device_id = str(uuid4())
    headers = {"X-Device-ID": device_id}

    session_id = create_session(api, device_id)

    detail = api.get(
        f"/sessions/{session_id}",
        headers=headers,
    )

    result = api.get(
        f"/sessions/{session_id}/results",
        headers=headers,
    )

    assert detail.status_code == 200
    assert result.status_code == 200
    assert detail.json() == result.json()


# 15. Perhitungan ringkasan postur pada riwayat
def test_history_posture_summary(client):
    api, _ = client
    device_id = str(uuid4())
    headers = {"X-Device-ID": device_id}

    session_id = create_session(
        api,
        device_id,
        ended=False,
    )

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
            "break_count": 2,
        },
    )

    assert ended.status_code == 200

    response = api.get(
        "/sessions",
        headers=headers,
    )

    assert response.status_code == 200

    item = response.json()["items"][0]

    assert item["good_posture_percentage"] == 75
    assert item["dominant_bad_posture"] == "membungkuk_ke_depan"
    assert item["dominant_bad_posture_seconds"] == 20
    assert item["posture_data_available"] is True
