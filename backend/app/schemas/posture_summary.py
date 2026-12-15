
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PostureType


class PostureSummaryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    posture_type: PostureType
    total_duration_seconds: int = Field(
        ge=0, strict=True
    )


class PostureSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    posture_type: PostureType
    total_duration_seconds: int
