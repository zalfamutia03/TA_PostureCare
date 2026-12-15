
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas import (
    PostureType,
    BadPostureType,
    MonitoringSessionCreate,
    MonitoringSessionEnd,
    PostureSummaryCreate,
    WarningSummaryCreate,
    AIRecommendationCreate,
)


def test_posture_categories():
    assert len(PostureType) == 4
    assert len(BadPostureType) == 3
    assert "tegak" not in [
        p.value for p in BadPostureType
    ]


def test_valid_device_id():
    device_id = uuid4()
    data = MonitoringSessionCreate(device_id=device_id)
    assert data.device_id == device_id


def test_invalid_device_id():
    with pytest.raises(ValidationError):
        MonitoringSessionCreate(device_id="invalid-id")


def test_valid_session_end():
    data = MonitoringSessionEnd(
        monitoring_seconds=3600,
        break_seconds=300,
        break_count=2,
    )
    assert data.monitoring_seconds == 3600
    assert data.break_seconds == 300
    assert data.break_count == 2


@pytest.mark.parametrize(
    "field",
    [
        "monitoring_seconds",
        "break_seconds",
        "break_count",
    ],
)
def test_negative_session_values(field):
    data = {
        "monitoring_seconds": 3600,
        "break_seconds": 300,
        "break_count": 2,
    }
    data[field] = -1

    with pytest.raises(ValidationError):
        MonitoringSessionEnd(**data)


@pytest.mark.parametrize(
    "value", [1.5, "100", True]
)
def test_invalid_duration_type(value):
    with pytest.raises(ValidationError):
        MonitoringSessionEnd(
            monitoring_seconds=value,
            break_seconds=0,
            break_count=0,
        )


@pytest.mark.parametrize("posture", list(PostureType))
def test_valid_posture_summary(posture):
    data = PostureSummaryCreate(
        posture_type=posture,
        total_duration_seconds=600,
    )
    assert data.posture_type == posture
    assert data.total_duration_seconds == 600


def test_invalid_posture_category():
    with pytest.raises(ValidationError):
        PostureSummaryCreate(
            posture_type="invalid",
            total_duration_seconds=600,
        )


def test_negative_posture_duration():
    with pytest.raises(ValidationError):
        PostureSummaryCreate(
            posture_type="tegak",
            total_duration_seconds=-1,
        )


@pytest.mark.parametrize(
    "posture", list(BadPostureType)
)
def test_valid_warning_summary(posture):
    data = WarningSummaryCreate(
        posture_type=posture,
        warning_count=3,
    )
    assert data.posture_type == posture
    assert data.warning_count == 3


def test_warning_for_good_posture():
    with pytest.raises(ValidationError):
        WarningSummaryCreate(
            posture_type="tegak",
            warning_count=1,
        )


def test_negative_warning_count():
    with pytest.raises(ValidationError):
        WarningSummaryCreate(
            posture_type="condong_ke_kiri",
            warning_count=-1,
        )


def test_valid_ai_recommendation():
    data = AIRecommendationCreate(
        recommendation="Pertahankan postur tegak."
    )
    assert data.recommendation == (
        "Pertahankan postur tegak."
    )


@pytest.mark.parametrize(
    "recommendation", ["", "   "]
)
def test_empty_ai_recommendation(recommendation):
    with pytest.raises(ValidationError):
        AIRecommendationCreate(
            recommendation=recommendation
        )


def test_recommendation_whitespace():
    data = AIRecommendationCreate(
        recommendation="  Pertahankan postur tegak.  "
    )
    assert data.recommendation == (
        "Pertahankan postur tegak."
    )


def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        MonitoringSessionCreate(
            device_id=uuid4(),
            username="test",
        )
