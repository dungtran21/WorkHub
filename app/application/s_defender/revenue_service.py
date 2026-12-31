from sqlalchemy import select

from app.application.s_defender.excel import read_excel
from app.infrastructure.db.models.s_defender import MonthlyRevenue
from app.infrastructure.db.session import session_for


def list_revenues():
    with session_for("s_defender") as session:
        return session.scalars(
            select(MonthlyRevenue).order_by(MonthlyRevenue.month.desc())
        ).all()


def import_revenues(data: bytes) -> None:
    rows = read_excel(data)
    with session_for("s_defender") as session:
        for month, (amount, note) in rows.items():
            item = session.scalar(
                select(MonthlyRevenue).where(MonthlyRevenue.month == month)
            )
            if item is None:
                item = MonthlyRevenue(month=month)
                session.add(item)
            item.amount = amount
            item.note = note
        session.commit()
