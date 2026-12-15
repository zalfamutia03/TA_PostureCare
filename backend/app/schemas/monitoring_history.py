
from pydantic import BaseModel, Field

from app.schemas.common import PostureType
from app.schemas.monitoring_session import MonitoringSessionResponse


class MonitoringHistoryItem(BaseModel):
    session: MonitoringSessionResponse

    good_posture_percentage: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    dominant_bad_posture: PostureType | None = None

    dominant_bad_posture_seconds: int = Field(ge=0)

    posture_data_available: bool


class MonitoringHistoryResponse(BaseModel):
    items: list[MonitoringHistoryItem]

    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_pages: int = Field(ge=0)
