
from pydantic import BaseModel, Field

from app.schemas.common import PostureType
from app.schemas.monitoring_session import MonitoringSessionResponse
from app.schemas.posture_summary import PostureSummaryResponse
from app.schemas.warning_summary import WarningSummaryResponse
from app.schemas.ai_recommendation import AIRecommendationResponse


class MonitoringResultResponse(BaseModel):
    session: MonitoringSessionResponse

    posture_summaries: list[PostureSummaryResponse]
    warning_summaries: list[WarningSummaryResponse]

    total_posture_seconds: int = Field(ge=0)
    unclassified_seconds: int = Field(ge=0)

    good_posture_seconds: int = Field(ge=0)
    bad_posture_seconds: int = Field(ge=0)

    good_posture_percentage: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    bad_posture_percentage: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    dominant_bad_posture: PostureType | None = None
    dominant_bad_posture_seconds: int = Field(ge=0)

    total_warning_count: int = Field(ge=0)

    posture_data_available: bool

    ai_recommendation: AIRecommendationResponse | None = None
