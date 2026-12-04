from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, DateTime, Date, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date, datetime

from app.db.database import Base
from app.models.user import User


class Cycle(Base):
    __tablename__ = "cycles"
    __table_args__ = (
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="chk_cycles_end_date",
        ),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", name="fk_cycles_user", ondelete="CASCADE"),
        nullable=False
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=True)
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
    user: Mapped["User"] = relationship(back_populates="cycles")
