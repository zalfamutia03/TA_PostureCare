
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MonitoringSessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: UUID


class MonitoringSessionEnd(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monitoring_seconds: int = Field(
        ge=0, strict=True
    )
    break_seconds: int = Field(
        ge=0, strict=True
    )
    break_count: int = Field(
        ge=0, strict=True
    )


class MonitoringSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: UUID
    started_at: datetime
    ended_at: datetime | None
    monitoring_seconds: int
    break_seconds: int
    break_count: int
