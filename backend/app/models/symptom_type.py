from sqlalchemy import BigInteger, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

class SymptomType(Base):
    __tablename__ = "symptom_types"
    __table_args__ = (
        UniqueConstraint("name", name="symptom_types_name_key"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    daily_log_symptoms: Mapped[list["DailyLogSymptom"]] = relationship(back_populates="symptom_type")
