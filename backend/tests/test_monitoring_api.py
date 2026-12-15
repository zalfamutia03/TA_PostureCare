
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.database import engine, get_db
from app.models import MonitoringSession


# ==========================================
# FIXTURE DATABASE DAN API CLIENT
# ==========================================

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


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def create_test_session(api):
    device_id = str(uuid4())

    response = api.post(
        "/sessions",
        json={"device_id": device_id},
    )

    assert response.status_code == 201

    return response.json()["id"], device_id


def end_payload():
    return {
        "monitoring_seconds": 60,
        "break_seconds": 10,
        "break_count": 1,
    }


# ==========================================
# START MONITORING API
# ==========================================

def test_start_monitoring_success(client):
    api, db = client
    device_id = str(uuid4())

    response = api.post(
        "/sessions",
        json={"device_id": device_id},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] > 0
    assert data["device_id"] == device_id
    assert data["started_at"] is not None
    assert data["ended_at"] is None
    assert data["monitoring_seconds"] == 0
    assert data["break_seconds"] == 0
    assert data["break_count"] == 0

    session = db.get(MonitoringSession, data["id"])

    assert session is not None
    assert session.device_id == device_id


def test_invalid_device_id(client):
    api, _ = client

    response = api.post(
        "/sessions",
        json={"device_id": "invalid-uuid"},
    )

    assert response.status_code == 422


def test_missing_device_id(client):
    api, _ = client

    response = api.post("/sessions", json={})

    assert response.status_code == 422


def test_extra_field_rejected(client):
    api, _ = client

    response = api.post(
        "/sessions",
        json={
            "device_id": str(uuid4()),
            "monitoring_seconds": 100,
        },
    )

    assert response.status_code == 422


def test_unique_session_id(client):
    api, _ = client
    device_id = str(uuid4())

    first = api.post(
        "/sessions",
        json={"device_id": device_id},
    )

    second = api.post(
        "/sessions",
        json={"device_id": device_id},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] != second.json()["id"]


# ==========================================
# END MONITORING API
# ==========================================

def test_end_monitoring_success(client):
    api, db = client
    session_id, device_id = create_test_session(api)

    response = api.patch(
        f"/sessions/{session_id}/end",
        headers={"X-Device-ID": device_id},
        json=end_payload(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == session_id
    assert data["ended_at"] is not None
    assert data["monitoring_seconds"] == 60
    assert data["break_seconds"] == 10
    assert data["break_count"] == 1

    db.expire_all()
    session = db.get(MonitoringSession, session_id)

    assert session is not None
    assert session.ended_at is not None
    assert session.ended_at >= session.started_at
    assert session.monitoring_seconds == 60
    assert session.break_seconds == 10
    assert session.break_count == 1


def test_end_monitoring_wrong_device(client):
    api, db = client
    session_id, _ = create_test_session(api)

    response = api.patch(
        f"/sessions/{session_id}/end",
        headers={"X-Device-ID": str(uuid4())},
        json=end_payload(),
    )

    assert response.status_code == 404

    db.expire_all()
    session = db.get(MonitoringSession, session_id)

    assert session is not None
    assert session.ended_at is None


def test_end_monitoring_twice(client):
    api, _ = client
    session_id, device_id = create_test_session(api)

    headers = {"X-Device-ID": device_id}

    first = api.patch(
        f"/sessions/{session_id}/end",
        headers=headers,
        json=end_payload(),
    )

    second = api.patch(
        f"/sessions/{session_id}/end",
        headers=headers,
        json=end_payload(),
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_end_monitoring_not_found(client):
    api, _ = client

    response = api.patch(
        "/sessions/-1/end",
        headers={"X-Device-ID": str(uuid4())},
        json=end_payload(),
    )

    assert response.status_code == 404


def test_end_monitoring_negative_duration(client):
    api, _ = client
    session_id, device_id = create_test_session(api)

    data = end_payload()
    data["monitoring_seconds"] = -1

    response = api.patch(
        f"/sessions/{session_id}/end",
        headers={"X-Device-ID": device_id},
        json=data,
    )

    assert response.status_code == 422


def test_end_monitoring_missing_device_id(client):
    api, _ = client
    session_id, _ = create_test_session(api)

    response = api.patch(
        f"/sessions/{session_id}/end",
        json=end_payload(),
    )

    assert response.status_code == 422


def test_end_monitoring_invalid_device_id(client):
    api, _ = client
    session_id, _ = create_test_session(api)

    response = api.patch(
        f"/sessions/{session_id}/end",
        headers={"X-Device-ID": "invalid-uuid"},
        json=end_payload(),
    )

    assert response.status_code == 422
