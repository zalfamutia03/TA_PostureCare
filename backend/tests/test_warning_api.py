
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import app
from app.database import engine, get_db
from app.models import WarningSummary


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


def warning_payload():
    return [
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
    ]


# 1. Penyimpanan warning berhasil
def test_save_warnings_success(client):
    api, db = client
    session_id, headers = create_session(api)

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=warning_payload(),
    )

    assert response.status_code == 200
    assert len(response.json()) == 3

    db.expire_all()

    rows = db.execute(
        select(WarningSummary).where(
            WarningSummary.session_id == session_id
        )
    ).scalars().all()

    assert len(rows) == 3
    assert sum(row.warning_count for row in rows) == 6


# 2. Pengiriman ulang tidak menggandakan warning
def test_replace_warnings(client):
    api, db = client
    session_id, headers = create_session(api)

    url = f"/sessions/{session_id}/warnings"

    first = api.put(
        url,
        headers=headers,
        json=warning_payload(),
    )

    data = warning_payload()
    data[0]["warning_count"] = 5

    second = api.put(
        url,
        headers=headers,
        json=data,
    )

    assert first.status_code == 200
    assert second.status_code == 200

    db.expire_all()

    rows = db.execute(
        select(WarningSummary).where(
            WarningSummary.session_id == session_id
        )
    ).scalars().all()

    assert len(rows) == 3
    assert sum(row.warning_count for row in rows) == 8


# 3. Kategori warning duplikat ditolak
def test_duplicate_warning(client):
    api, _ = client
    session_id, headers = create_session(api)

    data = warning_payload()
    data.append(data[0].copy())

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=data,
    )

    assert response.status_code == 422


# 4. Postur tegak tidak menerima warning
def test_warning_tegak_rejected(client):
    api, _ = client
    session_id, headers = create_session(api)

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=[
            {
                "posture_type": "tegak",
                "warning_count": 1,
            }
        ],
    )

    assert response.status_code == 422


# 5. Kategori tidak valid ditolak
def test_invalid_warning_type(client):
    api, _ = client
    session_id, headers = create_session(api)

    data = warning_payload()
    data[0]["posture_type"] = "invalid"

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=data,
    )

    assert response.status_code == 422


# 6. Warning negatif ditolak
def test_negative_warning_count(client):
    api, _ = client
    session_id, headers = create_session(api)

    data = warning_payload()
    data[0]["warning_count"] = -1

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=data,
    )

    assert response.status_code == 422


# 7. Perangkat lain tidak dapat mengubah warning
def test_warning_wrong_device(client):
    api, _ = client
    session_id, _ = create_session(api)

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers={"X-Device-ID": str(uuid4())},
        json=warning_payload(),
    )

    assert response.status_code == 404


# 8. Sesi tidak ditemukan
def test_warning_session_not_found(client):
    api, _ = client

    response = api.put(
        "/sessions/-1/warnings",
        headers={"X-Device-ID": str(uuid4())},
        json=warning_payload(),
    )

    assert response.status_code == 404


# 9. Sesi yang selesai tidak dapat diubah
def test_warning_after_session_ended(client):
    api, _ = client
    session_id, headers = create_session(api)

    ended = api.patch(
        f"/sessions/{session_id}/end",
        headers=headers,
        json={
            "monitoring_seconds": 60,
            "break_seconds": 10,
            "break_count": 1,
        },
    )

    assert ended.status_code == 200

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=warning_payload(),
    )

    assert response.status_code == 409


# 10. Jumlah warning nol diperbolehkan
def test_zero_warning_count(client):
    api, _ = client
    session_id, headers = create_session(api)

    data = warning_payload()

    for item in data:
        item["warning_count"] = 0

    response = api.put(
        f"/sessions/{session_id}/warnings",
        headers=headers,
        json=data,
    )

    assert response.status_code == 200

    assert all(
        item["warning_count"] == 0
        for item in response.json()
    )
