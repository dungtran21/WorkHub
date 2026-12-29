from html import escape

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select

from app.core.db import session_for
from app.services.s_defender.excel import read_excel
from app.services.s_defender.models import MonthlyRevenue
from app.web.layout import page

router = APIRouter()
URL = "/s-defender/revenue"


@router.get(URL, response_class=HTMLResponse)
def show():
    with session_for("s_defender") as session:
        items = session.scalars(
            select(MonthlyRevenue).order_by(MonthlyRevenue.month.desc())
        ).all()

    table = "".join(
        f"<tr><td>{i.month:%m/%Y}</td><td align='right'>{i.amount:,}</td>"
        f"<td>{escape(i.note or '')}</td></tr>"
        for i in items
    )
    total = sum(i.amount for i in items)
    body = f"""
<form method="post" action="{URL}" enctype="multipart/form-data">
  <input type="file" name="file" accept=".xlsx" required>
  <button>Nhập từ Excel</button>
</form>
<p>Tháng đã có sẽ được ghi đè bằng số trong file.</p>
<table border="1" cellpadding="8" style="border-collapse: collapse">
<tr><th>Tháng</th><th>Doanh thu (VNĐ)</th><th>Ghi chú</th></tr>
{table}
</table>
<p><b>Tổng: {total:,} VNĐ</b></p>
<p><a href="/s-defender">← Quay lại</a></p>"""
    return page("S-Defender: Doanh thu", body)


@router.post(URL)
def upload(file: UploadFile = File(...)):
    rows = read_excel(file.file.read())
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
    return RedirectResponse(URL, status_code=303)
