
from sqlalchemy import (
    Integer,
    String,
    Identity,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PostureSummary(Base):
    __tablename__ = "posture_summaries"

    id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True,
    )

    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("monitoring_sessions.id"),
        nullable=False,
    )

    posture_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    total_duration_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
    )

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "posture_type",
            name="uq_posture_session_type",
        ),
        CheckConstraint(
            "total_duration_seconds >= 0",
            name="chk_posture_duration",
        ),
        CheckConstraint(
            "posture_type IN ("
            "'tegak', "
            "'membungkuk_ke_depan', "
            "'condong_ke_kiri', "
            "'condong_ke_kanan')",
            name="chk_posture_type",
        ),
    )
