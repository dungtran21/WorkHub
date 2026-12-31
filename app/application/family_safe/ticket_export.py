from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from sqlalchemy import select

from app.application.family_safe.ticket_service import build_ticket_filters
from app.infrastructure.db.models.family_safe import Ticket
from app.infrastructure.db.session import session_for


def export_tickets_excel(status: str = "", q: str = "", deleted: int = 0) -> tuple[bytes, str]:
    where = build_ticket_filters(status, q, deleted)
    with session_for("family_safe") as session:
        tickets = session.scalars(
            select(Ticket).where(*where)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
        ).all()

    fields = [
        ("Mã", "code", 12), ("Tiêu đề", "title", 60), ("Người yêu cầu", "requester", 24),
        ("Số điện thoại", "phone", 16), ("Mã TB", "ma_tb", 16), ("Fiber", "fiber", 16),
        ("Tỉnh", "province", 14), ("Nguồn", "source", 24), ("Phân loại", "type", 12),
        ("Ưu tiên", "priority", 10), ("Trạng thái", "status", 13),
        ("Người hỗ trợ", "supporter", 14), ("Ngày tạo", "created_at", 17),
        ("Ngày hoàn thành", "completed_at", 17), ("Ghi chú", "note", 60),
    ]
    book = Workbook()
    sheet = book.active
    sheet.title = "Ticket"
    sheet.append([label for label, _, _ in fields])
    for row, t in enumerate(tickets, start=2):
        for col, (_, name, _) in enumerate(fields, start=1):
            value = getattr(t, name)
            cell = sheet.cell(row, col)
            if isinstance(value, datetime):
                cell.value = value.astimezone().replace(tzinfo=None)
                cell.number_format = "dd/mm/yyyy hh:mm"
            elif value:
                cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)
                cell.data_type = "s"  # luôn là chữ, không để Excel chạy như công thức
    for col, (_, _, width) in enumerate(fields):
        sheet.column_dimensions[chr(ord("A") + col)].width = width
    for cell in sheet[1]:
        cell.font = cell.font.copy(bold=True)
    sheet.freeze_panes = "B2"
    sheet.auto_filter.ref = sheet.dimensions

    output = BytesIO()
    book.save(output)
    filename = f"ticket_{datetime.now():%Y%m%d_%H%M}.xlsx"
    return output.getvalue(), filename
