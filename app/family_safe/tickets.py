from datetime import datetime, timezone
from html import escape

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.db import engine_for
from app.core.models import Message
from app.core.ui import page
from app.family_safe.models import Ticket, TicketMessage

router = APIRouter()
URL = "/family-safe/tickets"
STATUSES = ["Submitted", "In Progress", "Done"]
PRIORITIES = ["Low", "Normal", "High"]
TYPES = ["Issue", "Guide"]


def db():
    return Session(engine_for("family_safe"))


def options(values, selected):
    return "".join(
        f'<option {"selected" if v == selected else ""}>{v}</option>' for v in values
    )


def badge(status):
    return f'<span class="badge s{STATUSES.index(status)}">{status}</span>'


@router.get(URL, response_class=HTMLResponse)
def ticket_list(status: str = "", q: str = ""):
    query = select(Ticket).order_by(Ticket.id.desc()).limit(200)
    if status:
        query = query.where(Ticket.status == status)
    if q:
        fields = (Ticket.code, Ticket.title, Ticket.requester, Ticket.phone)
        query = query.where(or_(*[f.ilike(f"%{q}%") for f in fields]))
    with db() as session:
        counts = dict(session.execute(
            select(Ticket.status, func.count()).group_by(Ticket.status)).all())
        tickets = session.scalars(query).all()

    stats = "".join(
        f'<a class="card" href="{URL}?status={s}">{s}<br><big>{counts.get(s, 0)}</big></a>'
        for s in STATUSES
    )
    rows = "".join(
        f'<tr><td><a href="{URL}/{t.id}">{t.code}</a></td><td>{escape(t.title)}</td>'
        f'<td>{escape(t.requester or "")}</td><td>{escape(t.phone or "")}</td>'
        f'<td>{t.priority}</td><td>{badge(t.status)}</td></tr>'
        for t in tickets
    ) or '<tr><td colspan="6">Chưa có ticket</td></tr>'

    body = f"""
<div class="cards">{stats}</div>
<form class="bar">
  <input name="q" value="{escape(q)}" placeholder="Tìm mã, tiêu đề, tên, SĐT">
  <button>Tìm</button> <a href="{URL}">Xem tất cả</a>
</form>
<button type="button" onclick="document.getElementById('new').showModal()">+ Tạo ticket</button>
<dialog id="new">
<h2>Tạo ticket</h2>
<form method="post" class="grid">
  <label class="full">Tiêu đề *<input name="title" maxlength="300" required></label>
  <label>Người yêu cầu<input name="requester" maxlength="200"></label>
  <label>Số điện thoại<input name="phone" maxlength="20"></label>
  <label>Phân loại<select name="type">{options(TYPES, "Issue")}</select></label>
  <label>Ưu tiên<select name="priority">{options(PRIORITIES, "Normal")}</select></label>
  <label class="full">Người hỗ trợ<input name="supporter" maxlength="100"></label>
  <label class="full">Nội dung, ghi chú<textarea name="note"></textarea></label>
  <div class="full bar">
    <button>Lưu</button>
    <button formmethod="dialog" formnovalidate class="ghost">Hủy</button>
  </div>
</form>
</dialog>
<table><tr><th>Mã</th><th>Tiêu đề</th><th>Người yêu cầu</th><th>SĐT</th><th>Ưu tiên</th><th>Trạng thái</th></tr>{rows}</table>"""
    return page("Ticket", body, "family-safe", "tickets")


@router.post(URL)
def create(title: str = Form(...), requester: str = Form(""), phone: str = Form(""),
           type: str = Form("Issue"), priority: str = Form("Normal"),
           supporter: str = Form(""), note: str = Form("")):
    if type not in TYPES or priority not in PRIORITIES:
        raise HTTPException(400, "Giá trị không hợp lệ")
    with db() as session:
        ticket = Ticket(title=title[:300], requester=requester[:200], phone=phone[:20],
                        type=type, priority=priority,
                        supporter=supporter[:100], note=note)
        session.add(ticket)
        session.flush()
        ticket_id = ticket.id
        ticket.code = f"VFS-{ticket_id:05d}"
        session.commit()
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)


@router.get(URL + "/{ticket_id}", response_class=HTMLResponse)
def detail(ticket_id: int):
    with db() as session:
        t = session.get(Ticket, ticket_id)
        if t is None:
            raise HTTPException(404, "Không có ticket này")
        messages = session.scalars(
            select(Message)
            .join(TicketMessage, TicketMessage.message_id == Message.id)
            .where(TicketMessage.ticket_id == ticket_id)
            .order_by(Message.sent_at)).all()

    chat = "".join(
        f'<p><b>{escape(m.sender_name or m.sender_id)}</b> '
        f'{m.sent_at.astimezone():%d/%m %H:%M}<br>{escape(m.content)}</p>'
        for m in messages
    ) or "<p>Chưa có tin nhắn.</p>"

    body = f"""
<p><a href="{URL}">← Danh sách</a></p>
<p>{badge(t.status)} {escape(t.title)}<br>
{escape(t.requester or "")} {escape(t.phone or "")}</p>
<form method="post" class="bar">
  <label>Trạng thái <select name="status">{options(STATUSES, t.status)}</select></label>
  <label>Ưu tiên <select name="priority">{options(PRIORITIES, t.priority)}</select></label>
  <input name="supporter" value="{escape(t.supporter or '')}" placeholder="Người hỗ trợ" maxlength="100">
  <textarea name="note" placeholder="Ghi chú kết quả">{escape(t.note or "")}</textarea>
  <button>Cập nhật</button>
</form>
<h3>Tin nhắn</h3>{chat}"""
    return page(t.code, body, "family-safe", "tickets")


@router.post(URL + "/{ticket_id}")
def update(ticket_id: int, status: str = Form(...), priority: str = Form(...),
           supporter: str = Form(""), note: str = Form("")):
    if status not in STATUSES or priority not in PRIORITIES:
        raise HTTPException(400, "Giá trị không hợp lệ")
    with db() as session:
        t = session.get(Ticket, ticket_id)
        if t is None:
            raise HTTPException(404, "Không có ticket này")
        t.status, t.priority = status, priority
        t.supporter, t.note = supporter[:100], note
        if status != "Done":
            t.completed_at = None
        elif t.completed_at is None:
            t.completed_at = datetime.now(timezone.utc)
        session.commit()
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)