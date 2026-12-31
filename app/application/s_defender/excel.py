import re
from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from app.domain.exceptions import ValidationError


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


def read_excel(data: bytes) -> dict[date, tuple[int, str | None]]:
    try:
        sheet = load_workbook(BytesIO(data), data_only=True).worksheets[0]
    except Exception:
        raise ValidationError("Không đọc được file. Hãy dùng file .xlsx")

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
        raise ValidationError(errors)
    if not rows:
        raise ValidationError("File không có dữ liệu")
    return rows
