
from datetime import datetime

from sqlalchemy import (
    Integer,
    Text,
    DateTime,
    Identity,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"

    id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True,
    )

    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("monitoring_sessions.id"),
        nullable=False,
        unique=True,
    )

    recommendation: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
