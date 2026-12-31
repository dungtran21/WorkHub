from datetime import date

from sqlalchemy import BigInteger, CheckConstraint, Date, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.common import Base


class MonthlyRevenue(Base):
    __tablename__ = "monthly_revenues"
    __table_args__ = (CheckConstraint("extract(day from month) = 1"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    month: Mapped[date] = mapped_column(Date, unique=True)
    amount: Mapped[int] = mapped_column(BigInteger)
    note: Mapped[str | None] = mapped_column(Text)


TABLES = [MonthlyRevenue]
