
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AIRecommendationCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    recommendation: str = Field(min_length=1)


class AIRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    recommendation: str
    created_at: datetime
