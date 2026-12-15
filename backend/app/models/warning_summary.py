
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


class WarningSummary(Base):
    __tablename__ = "warning_summaries"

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

    warning_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0"),
    )

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "posture_type",
            name="uq_warning_session_type",
        ),
        CheckConstraint(
            "warning_count >= 0",
            name="chk_warning_count",
        ),
        CheckConstraint(
            "posture_type IN ("
            "'membungkuk_ke_depan', "
            "'condong_ke_kiri', "
            "'condong_ke_kanan')",
            name="chk_warning_posture_type",
        ),
    )
