from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    UniqueConstraint,
    Date,
    Text,
    DateTime,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date, datetime

from app.db.database import Base
from app.models.user import User


class DailyLog(Base):
    __tablename__ = "daily_logs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "log_date",
            name="uq_daily_logs_user_date"
        ),
        # Database-level ranges, mirroring the existing schema. The API applies
        # its own (stricter) validation in app/schemas/daily_log.py.
        CheckConstraint(
            "bleeding_level >= 0 AND bleeding_level <= 5",
            name="daily_logs_bleeding_level_check",
        ),
        CheckConstraint(
            "mood_level >= 0 AND mood_level <= 5",
            name="daily_logs_mood_level_check",
        ),
        CheckConstraint(
            "pain_level >= 0 AND pain_level <= 5",
            name="daily_logs_pain_level_check",
        ),
        CheckConstraint(
            "sleep_quality >= 0 AND sleep_quality <= 5",
            name="daily_logs_sleep_quality_check",
        ),
        CheckConstraint(
            "stress_level >= 0 AND stress_level <= 5",
            name="daily_logs_stress_level_check",
        ),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", name="fk_daily_logs_user", ondelete="CASCADE"),
        nullable=False
    )
    log_date: Mapped[date] = mapped_column(Date, nullable=False)
    # Nullable in the existing database; the API always requires a value.
    bleeding_level: Mapped[int] = mapped_column(nullable=True)
    mood_level: Mapped[int] = mapped_column(nullable=True)
    pain_level: Mapped[int] = mapped_column(nullable=True)
    sleep_quality: Mapped[int] = mapped_column(nullable=True)
    stress_level: Mapped[int] = mapped_column(nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False
        )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False
        )
    user: Mapped["User"] = relationship(back_populates="daily_logs")
    daily_log_symptoms: Mapped[list["DailyLogSymptom"]] = relationship(
        back_populates="daily_log",
        cascade="all, delete-orphan"
    )
