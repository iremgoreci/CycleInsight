from sqlalchemy import BigInteger, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.daily_log import DailyLog
from app.models.symptom_type import SymptomType


class DailyLogSymptom(Base):
    __tablename__ = "daily_log_symptoms"
    __table_args__ = (
        UniqueConstraint(
            "daily_log_id",
            "symptom_type_id",
            name="uq_daily_log_symptom"
        ),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    daily_log_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("daily_logs.id", name="fk_dls_daily_log", ondelete="CASCADE"),
        nullable=False
    )
    symptom_type_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("symptom_types.id", name="fk_dls_symptom", ondelete="CASCADE"),
        nullable=False
    )
    daily_log: Mapped["DailyLog"] = relationship(back_populates="daily_log_symptoms")
    symptom_type: Mapped["SymptomType"] = relationship(back_populates="daily_log_symptoms")
