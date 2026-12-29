from datetime import datetime, timezone
from html import escape
from urllib.parse import urlencode

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import Integer, cast, func, or_, select

from app.core.db import session_for
from app.core.models import Message
from app.services.family_safe.models import Ticket, TicketMessage
from app.web.layout import options, page

router = APIRouter()
URL = "/family-safe/tickets"
STATUSES = ["In Progress", "Done"]
COLORS = {"In Progress": 1, "Done": 2}  # giữ nguyên màu nhãn cũ
PRIORITIES = ["Thường", "Medium", "High", "Critical"]
TYPES = ["Thường", "Hướng dẫn"]
PAGE_SIZE = 50


def badge(status: str) -> str:
    color = COLORS.get(status, 1)
    return f'<span class="badge s{color}">{escape(status)}</span>'


def cut(value, width: int) -> str:
    # quá rộng thì hiện "...", rê chuột vào một lúc sẽ hiện đủ nội dung
    text = escape(value or "")
    return (f'<div style="max-width:{width}px;white-space:nowrap;overflow:hidden;'
            f'text-overflow:ellipsis" title="{text}">{text}</div>')


def next_code(session) -> str:
    # khóa để 2 người tạo cùng lúc không bị trùng mã; tự mở khóa khi commit
    session.execute(select(func.pg_advisory_xact_lock(2026)))
    last = session.scalar(
        select(func.max(cast(func.substring(Ticket.code, "[0-9]+$"), Integer))))
    return f"VFS-{(last or 0) + 1}"


def get_ticket(session, ticket_id: int) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(404, "Không có ticket này")
    return ticket


def form_fields(t=None) -> str:
    def value(name):
        return escape((getattr(t, name) or "") if t else "")

    def field(name, label, css=""):
        return f'<label class="{css}">{label}<input name="{name}" value="{value(name)}"></label>'

    def select_box(name, label, values, default):
        current = getattr(t, name) if t else default
        return f'<label>{label}<select name="{name}">{options(values, current)}</select></label>'

    return (
        f'<label class="full">Tiêu đề *<input name="title" value="{value("title")}" required></label>'
        + field("requester", "Người yêu cầu")
        + field("phone", "Số điện thoại")
        + field("ma_tb", "Mã thuê bao")
        + field("fiber", "Tài khoản Fiber")
        + field("province", "Tỉnh")
        + field("source", "Nguồn")
        + select_box("type", "Phân loại", TYPES, "Thường")
        + select_box("priority", "Ưu tiên", PRIORITIES, "Thường")
        + select_box("status", "Trạng thái", STATUSES, "In Progress")
        + field("supporter", "Người hỗ trợ")
        + f'<label class="full">Nội dung, ghi chú<textarea name="note">{value("note")}</textarea></label>'
    )


def read_form(title: str = Form(...), requester: str = Form(""), phone: str = Form(""),
              ma_tb: str = Form(""), fiber: str = Form(""), province: str = Form(""),
              source: str = Form(""), type: str = Form("Thường"),
              priority: str = Form("Thường"), status: str = Form("In Progress"),
              supporter: str = Form(""), note: str = Form("")) -> dict:
    if type not in TYPES or priority not in PRIORITIES or status not in STATUSES:
        raise HTTPException(400, "Giá trị không hợp lệ")
    if not title.strip():
        raise HTTPException(400, "Thiếu tiêu đề")
    data = {"title": title.strip(), "type": type, "priority": priority, "status": status,
            "note": note.strip() or None, "supporter": supporter.strip()[:100] or None}
    for name, raw in (("requester", requester), ("phone", phone), ("ma_tb", ma_tb),
                      ("fiber", fiber), ("province", province), ("source", source)):
        data[name] = raw.strip() or None
    return data


def set_completed(ticket: Ticket) -> None:
    if ticket.status != "Done":
        ticket.completed_at = None
    elif ticket.completed_at is None:
        ticket.completed_at = datetime.now(timezone.utc)


@router.get(URL, response_class=HTMLResponse)
def ticket_list(status: str = "", q: str = "", p: int = 1, deleted: int = 0):
    where = [Ticket.deleted_at.is_not(None) if deleted else Ticket.deleted_at.is_(None)]
    if status:
        where.append(Ticket.status == status)
    if q.strip():
        columns = (Ticket.code, Ticket.title, Ticket.requester, Ticket.phone,
                   Ticket.ma_tb, Ticket.fiber)
        where.append(or_(*[c.icontains(q.strip(), autoescape=True) for c in columns]))

    with session_for("family_safe") as session:
        counts = dict(session.execute(
            select(Ticket.status, func.count())
            .where(Ticket.deleted_at.is_(None))
            .group_by(Ticket.status)).all())
        total = session.scalar(select(func.count()).select_from(Ticket).where(*where))
        pages = max(1, -(-total // PAGE_SIZE))
        p = min(max(p, 1), pages)
        tickets = session.scalars(
            select(Ticket).where(*where)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .offset((p - 1) * PAGE_SIZE).limit(PAGE_SIZE)).all()

    def link(number, label):
        query = urlencode({"status": status, "q": q, "deleted": deleted, "p": number})
        return f'<a href="{URL}?{escape(query)}">{label}</a>'

    def chip(value, label, css, count):
        ring = "box-shadow:0 0 0 2px currentColor;" if value == status and not deleted else ""
        return (f'<a class="badge {css}" href="{URL}?{urlencode({"status": value})}" '
                f'style="{ring}padding:6px 14px;text-decoration:none">{label} <b>{count}</b></a>')

    stats = chip("", "Tất cả", "", sum(counts.values())) + "".join(
        chip(v, v, f"s{COLORS[v]}", counts.get(v, 0)) for v in STATUSES)
    def status_box(t):
        # đổi là lưu ngay; rời khỏi Done thì hỏi lại vì sẽ mất ngày hoàn thành
        ask = ("if(!confirm('Mở lại ticket sẽ xóa ngày hoàn thành. Tiếp tục?'))"
               "{this.form.reset();return}") if t.status == "Done" else ""
        return (f'<form method="post" action="{URL}/{t.id}/status" style="margin:0">'
                f'<input type="hidden" name="back_status" value="{escape(status)}">'
                f'<input type="hidden" name="q" value="{escape(q)}">'
                f'<input type="hidden" name="p" value="{p}">'
                f'<select name="status" class="badge s{COLORS.get(t.status, 1)}" '
                f'style="appearance:none;border:0;width:auto;margin:0;padding:4px 12px;'
                f'border-radius:999px;font-size:13px;cursor:pointer;text-align:center" '
                f'onchange="{ask}this.form.submit()">'
                f'{options(STATUSES, t.status)}</select></form>')

    def pick(t):
        return (f'<td class="pick"><input type="checkbox" name="ids" value="{t.id}" form="bulk" '
                f'data-done="{int(t.status == "Done")}" onchange="picked()" style="width:auto"></td>')

    head = "" if deleted else (
        '<th><input type="checkbox" id="all" style="width:auto" title="Chọn cả trang" '
        'onchange="document.querySelectorAll(\'[name=ids]\').forEach(b=>b.checked=this.checked);picked()"></th>')

    rows = "".join(
        f'<tr class="row" onclick="if(!event.target.closest(\'a,form,input,.pick\'))location.href=\'{URL}/{t.id}\'">'
        f'{"" if deleted else pick(t)}'
        f'<td style="white-space:nowrap"><a href="{URL}/{t.id}">{escape(t.code or "")}</a></td>'
        f'<td>{cut(t.title, 420)}</td><td>{cut(t.requester, 180)}</td>'
        f'<td>{cut(t.ma_tb, 200)}</td><td>{cut(t.fiber, 160)}</td>'
        f'<td>{escape(t.priority)}</td><td>{badge(t.status) if deleted else status_box(t)}</td></tr>'
        for t in tickets
    ) or '<tr><td colspan="8">Không có ticket nào</td></tr>'
    nav = " &nbsp; ".join(filter(None, [
        link(1, "Đầu") if p > 1 else "",
        link(p - 1, "Trước") if p > 1 else "",
        f"Trang {p}/{pages} ({total} ticket)",
        link(p + 1, "Sau") if p < pages else "",
        link(pages, "Cuối") if p < pages else "",
    ]))
    trash = (f'<a href="{URL}">Về danh sách</a>' if deleted
             else f'<a href="{URL}?deleted=1">Ticket đã xóa</a>')

    body = f"""
<style>#scroll th{{position:sticky;top:0;z-index:1;background:#f8f9fc}} tr.row{{cursor:pointer}} tr.row:hover td{{background:#e8edff}}</style>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-bottom:8px">
  {stats}
  <span style="flex:1"></span>
  {trash}
  <button type="button" onclick="document.getElementById('new').showModal()">+ Tạo ticket</button>
</div>
<dialog id="new">
<h2>Tạo ticket</h2>
<form method="post" class="grid">
  {form_fields()}
  <div class="full bar">
    <button>Lưu</button>
    <button formmethod="dialog" formnovalidate class="ghost">Hủy</button>
  </div>
</form>
</dialog>
<form id="bulk" method="post" action="{URL}-bulk" class="bar" hidden onsubmit="return checkBulk()">
  <b id="count"></b>
  <input type="hidden" name="back_status" value="{escape(status)}">
  <input type="hidden" name="q" value="{escape(q)}">
  <input type="hidden" name="p" value="{p}">
  <select name="status" required><option value="">Chọn trạng thái mới</option>{options(STATUSES, "")}</select>
  <button>Đổi trạng thái</button>
</form>
<script>
function picked() {{
  const n = document.querySelectorAll('[name=ids]:checked').length;
  document.getElementById('bulk').hidden = n === 0;
  document.getElementById('count').textContent = 'Đã chọn ' + n + ' ticket';
  fit();
}}
function checkBulk() {{
  const boxes = [...document.querySelectorAll('[name=ids]:checked')];
  const status = document.querySelector('#bulk [name=status]').value;
  const reopen = status === 'Done' ? 0 : boxes.filter(b => b.dataset.done === '1').length;
  let ask = 'Đổi ' + boxes.length + ' ticket sang ' + status + '?';
  if (reopen) ask += ' Có ' + reopen + ' ticket đang Done sẽ mất ngày hoàn thành.';
  return confirm(ask);
}}
</script>
<div id="scroll" style="overflow:auto">
<table><tr>{head}<th>Mã</th><th>Tiêu đề</th><th>Người yêu cầu</th><th>Mã TB</th><th>Fiber</th><th>Ưu tiên</th><th>Trạng thái</th></tr>{rows}</table>
</div>
<div id="foot" style="padding-top:8px;text-align:center">{nav}</div>
<script>
// bảng chỉ cao vừa phần còn lại của màn hình, cuộn bên trong bảng
function fit() {{
  const box = document.getElementById('scroll');
  const main = document.querySelector('main');
  const used = box.getBoundingClientRect().top + window.scrollY
    + document.getElementById('foot').offsetHeight
    + parseFloat(getComputedStyle(main).paddingBottom) + 4;
  box.style.maxHeight = Math.max(200, window.innerHeight - used) + 'px';
}}
window.addEventListener('resize', fit);
window.addEventListener('load', fit);
fit();
</script>"""
    return page("Ticket", body, "family-safe", "tickets")


@router.post(URL)
def create(title: str = Form(...), requester: str = Form(""), phone: str = Form(""),
           ma_tb: str = Form(""), fiber: str = Form(""), province: str = Form(""),
           source: str = Form(""), type: str = Form("Thường"),
           priority: str = Form("Thường"), status: str = Form("In Progress"),
           supporter: str = Form(""), note: str = Form("")):
    data = read_form(title, requester, phone, ma_tb, fiber, province, source,
                     type, priority, status, supporter, note)
    with session_for("family_safe") as session:
        ticket = Ticket(code=next_code(session), **data)
        set_completed(ticket)
        session.add(ticket)
        session.commit()
        ticket_id = ticket.id
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)


@router.get(URL + "/{ticket_id}", response_class=HTMLResponse)
def detail(ticket_id: int):
    with session_for("family_safe") as session:
        t = get_ticket(session, ticket_id)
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

    times = f"Tạo lúc {t.created_at.astimezone():%d/%m/%Y %H:%M}"
    if t.completed_at:
        times += f", hoàn thành {t.completed_at.astimezone():%d/%m/%Y %H:%M}"

    if t.deleted_at:
        actions = f"""<p><b>Ticket này đã xóa.</b></p>
<form method="post" action="{URL}/{t.id}/restore"><button>Khôi phục</button></form>"""
    else:
        actions = f"""<form method="post" class="grid">
  {form_fields(t)}
  <div class="full bar"><button>Cập nhật</button></div>
</form>
<form method="post" action="{URL}/{t.id}/delete"
      onsubmit="return confirm('Xóa ticket này?')">
  <button style="background:#c62828">Xóa ticket</button>
</form>"""

    body = f"""
<p style="position:sticky;top:8px;z-index:1"><a href="{URL}" style="display:inline-block;background:#fff;
padding:8px 14px;border:1px solid #d5d9e6;border-radius:8px;text-decoration:none">← Danh sách</a></p>
<p>{badge(t.status)} {escape(t.title)}<br>{times}</p>
{actions}
<h3>Tin nhắn</h3>{chat}"""
    return page(t.code or "Ticket", body, "family-safe", "tickets")


@router.post(URL + "/{ticket_id}")
def update(ticket_id: int, title: str = Form(...), requester: str = Form(""),
           phone: str = Form(""), ma_tb: str = Form(""), fiber: str = Form(""),
           province: str = Form(""), source: str = Form(""), type: str = Form(...),
           priority: str = Form(...), status: str = Form(...),
           supporter: str = Form(""), note: str = Form("")):
    data = read_form(title, requester, phone, ma_tb, fiber, province, source,
                     type, priority, status, supporter, note)
    with session_for("family_safe") as session:
        t = get_ticket(session, ticket_id)
        if t.deleted_at:
            raise HTTPException(400, "Ticket đã xóa, hãy khôi phục trước")
        for name, val in data.items():
            setattr(t, name, val)
        set_completed(t)
        session.commit()
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)


@router.post(URL + "/{ticket_id}/status")
def change_status(ticket_id: int, status: str = Form(...), back_status: str = Form(""),
                  q: str = Form(""), p: int = Form(1)):
    if status not in STATUSES:
        raise HTTPException(400, "Giá trị không hợp lệ")
    with session_for("family_safe") as session:
        t = get_ticket(session, ticket_id)
        if t.deleted_at:
            raise HTTPException(400, "Ticket đã xóa, hãy khôi phục trước")
        t.status = status
        set_completed(t)
        session.commit()
    query = urlencode({"status": back_status, "q": q, "p": p})
    return RedirectResponse(f"{URL}?{query}", status_code=303)


@router.post(URL + "-bulk")
def change_many(status: str = Form(...), ids: list[int] = Form([]),
                back_status: str = Form(""), q: str = Form(""), p: int = Form(1)):
    if status not in STATUSES:
        raise HTTPException(400, "Giá trị không hợp lệ")
    with session_for("family_safe") as session:
        tickets = session.scalars(
            select(Ticket).where(Ticket.id.in_(ids), Ticket.deleted_at.is_(None))).all()
        for t in tickets:
            t.status = status
            set_completed(t)
        session.commit()
    query = urlencode({"status": back_status, "q": q, "p": p})
    return RedirectResponse(f"{URL}?{query}", status_code=303)


@router.post(URL + "/{ticket_id}/delete")
def delete(ticket_id: int):
    with session_for("family_safe") as session:
        get_ticket(session, ticket_id).deleted_at = datetime.now(timezone.utc)
        session.commit()
    return RedirectResponse(URL, status_code=303)


@router.post(URL + "/{ticket_id}/restore")
def restore(ticket_id: int):
    with session_for("family_safe") as session:
        get_ticket(session, ticket_id).deleted_at = None
        session.commit()
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)