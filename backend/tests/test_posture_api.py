
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import app
from app.database import engine, get_db
from app.models import MonitoringSession, PostureSummary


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


def posture_payload():
    return [
        {
            "posture_type": "tegak",
            "total_duration_seconds": 40,
        },
        {
            "posture_type": "membungkuk_ke_depan",
            "total_duration_seconds": 10,
        },
        {
            "posture_type": "condong_ke_kiri",
            "total_duration_seconds": 5,
        },
        {
            "posture_type": "condong_ke_kanan",
            "total_duration_seconds": 5,
        },
    ]


def end_payload(seconds=60):
    return {
        "monitoring_seconds": seconds,
        "break_seconds": 10,
        "break_count": 1,
    }


# 1. Penyimpanan empat kategori postur
def test_save_postures_success(client):
    api, db = client
    session_id, headers = create_session(api)

    response = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=posture_payload(),
    )

    assert response.status_code == 200
    assert len(response.json()) == 4

    db.expire_all()

    rows = db.execute(
        select(PostureSummary).where(
            PostureSummary.session_id == session_id
        )
    ).scalars().all()

    assert len(rows) == 4
    assert sum(
        row.total_duration_seconds for row in rows
    ) == 60


# 2. Pengiriman ulang tidak menggandakan durasi
def test_replace_postures(client):
    api, db = client
    session_id, headers = create_session(api)

    url = f"/sessions/{session_id}/postures"

    first = api.put(
        url,
        headers=headers,
        json=posture_payload(),
    )

    data = posture_payload()
    data[0]["total_duration_seconds"] = 50

    second = api.put(
        url,
        headers=headers,
        json=data,
    )

    assert first.status_code == 200
    assert second.status_code == 200

    db.expire_all()

    rows = db.execute(
        select(PostureSummary).where(
            PostureSummary.session_id == session_id
        )
    ).scalars().all()

    assert len(rows) == 4
    assert sum(
        row.total_duration_seconds for row in rows
    ) == 70


# 3. Kategori duplikat ditolak
def test_duplicate_posture(client):
    api, _ = client
    session_id, headers = create_session(api)

    data = posture_payload()
    data.append(data[0].copy())

    response = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=data,
    )

    assert response.status_code == 422


# 4. Kategori tidak valid ditolak
def test_invalid_posture_type(client):
    api, _ = client
    session_id, headers = create_session(api)

    data = posture_payload()
    data[0]["posture_type"] = "invalid"

    response = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=data,
    )

    assert response.status_code == 422


# 5. Durasi negatif ditolak
def test_negative_posture_duration(client):
    api, _ = client
    session_id, headers = create_session(api)

    data = posture_payload()
    data[0]["total_duration_seconds"] = -10

    response = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=data,
    )

    assert response.status_code == 422


# 6. Perangkat lain tidak dapat mengubah sesi
def test_posture_wrong_device(client):
    api, _ = client
    session_id, _ = create_session(api)

    response = api.put(
        f"/sessions/{session_id}/postures",
        headers={"X-Device-ID": str(uuid4())},
        json=posture_payload(),
    )

    assert response.status_code == 404


# 7. Sesi tidak ditemukan
def test_posture_session_not_found(client):
    api, _ = client

    response = api.put(
        "/sessions/-1/postures",
        headers={"X-Device-ID": str(uuid4())},
        json=posture_payload(),
    )

    assert response.status_code == 404


# 8. Sesi selesai tidak dapat diubah
def test_posture_after_session_ended(client):
    api, _ = client
    session_id, headers = create_session(api)

    end_response = api.patch(
        f"/sessions/{session_id}/end",
        headers=headers,
        json=end_payload(),
    )

    assert end_response.status_code == 200

    response = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=posture_payload(),
    )

    assert response.status_code == 409


# 9. Total postur sama dengan durasi monitoring
def test_posture_duration_equal_monitoring(client):
    api, _ = client
    session_id, headers = create_session(api)

    saved = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=posture_payload(),
    )

    assert saved.status_code == 200

    response = api.patch(
        f"/sessions/{session_id}/end",
        headers=headers,
        json=end_payload(60),
    )

    assert response.status_code == 200


# 10. Total postur lebih kecil dari monitoring
def test_posture_duration_less_than_monitoring(client):
    api, _ = client
    session_id, headers = create_session(api)

    saved = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=posture_payload(),
    )

    assert saved.status_code == 200

    response = api.patch(
        f"/sessions/{session_id}/end",
        headers=headers,
        json=end_payload(90),
    )

    assert response.status_code == 200


# 11. Total postur melebihi monitoring ditolak
def test_posture_duration_exceeds_monitoring(client):
    api, db = client
    session_id, headers = create_session(api)

    saved = api.put(
        f"/sessions/{session_id}/postures",
        headers=headers,
        json=posture_payload(),
    )

    assert saved.status_code == 200

    response = api.patch(
        f"/sessions/{session_id}/end",
        headers=headers,
        json=end_payload(30),
    )

    assert response.status_code == 422

    db.expire_all()

    session = db.get(MonitoringSession, session_id)

    assert session is not None
    assert session.ended_at is None
