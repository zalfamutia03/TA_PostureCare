
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import BadPostureType


class WarningSummaryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    posture_type: BadPostureType
    warning_count: int = Field(
        ge=0, strict=True
    )


class WarningSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    posture_type: BadPostureType
    warning_count: int
