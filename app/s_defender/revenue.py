import re
from datetime import date
from html import escape
from io import BytesIO

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import engine_for
from app.s_defender.models import MonthlyRevenue
from app.core.ui import page
from app.core.db import engine_for
from app.core.ui import page
from app.s_defender.models import MonthlyRevenue

router = APIRouter()
URL = "/s-defender/revenue"


def parse_month(value):
    if isinstance(value, date):
        return date(value.year, value.month, 1)
    match = re.fullmatch(r"(\d{1,2})/(\d{4})", str(value).strip())
    if match and 1 <= int(match[1]) <= 12:
        return date(int(match[2]), int(match[1]), 1)
    return None


def parse_amount(value):
    if isinstance(value, (int, float)):
        return int(value) if value >= 0 and value == int(value) else None
    text = str(value).strip()
    if re.fullmatch(r"\d+|\d{1,3}([.,]\d{3})+", text):
        return int(re.sub(r"[.,]", "", text))
    return None


def read_excel(data):
    try:
        sheet = load_workbook(BytesIO(data), data_only=True).worksheets[0]
    except Exception:
        raise HTTPException(400, "Không đọc được file. Hãy dùng file .xlsx")

    rows, errors = {}, []
    for number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        month_value, amount_value, note = (list(row) + [None] * 3)[:3]
        if month_value is None and amount_value is None:
            continue
        month = parse_month(month_value)
        amount = parse_amount(amount_value)
        if month is None or amount is None:
            errors.append(f"Dòng {number}: sai tháng hoặc số tiền")
        elif month in rows:
            errors.append(f"Dòng {number}: trùng tháng")
        else:
            rows[month] = (amount, None if note is None else str(note))

    if errors:
        raise HTTPException(400, errors)
    if not rows:
        raise HTTPException(400, "File không có dữ liệu")
    return rows


@router.get(URL, response_class=HTMLResponse)
def show():
    with Session(engine_for("s_defender")) as session:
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
    with Session(engine_for("s_defender")) as session:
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