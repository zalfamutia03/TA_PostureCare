
from pydantic import BaseModel, Field, ConfigDict


class PostureInput(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        strict=True
    )

    offset: float = Field(..., ge=0)

    neck_inclination: float = Field(
        ..., ge=0, le=180
    )

    torso_inclination: float = Field(
        ..., ge=0, le=180
    )


class PostureOutput(BaseModel):

    status: str
    prediction: int
    posture: str
    model_version: str
