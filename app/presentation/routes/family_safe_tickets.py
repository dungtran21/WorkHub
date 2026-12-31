from html import escape
from urllib.parse import urlencode

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.application.family_safe.ticket_export import export_tickets_excel
from app.application.family_safe.ticket_service import (
    bulk_change_status, change_ticket_status, create_ticket, delete_ticket,
    get_ticket_detail, list_tickets, restore_ticket, update_ticket,
    validate_ticket_data,
)
from app.domain.exceptions import NotFoundError, ValidationError
from app.domain.family_safe import (TICKET_PRIORITIES, TICKET_STATUS_COLORS,
                                    TICKET_STATUSES, TICKET_TYPES)
from app.presentation.layout import (button, input_field, options, page,
                                     select_field, textarea_field)

router = APIRouter()
URL = "/family-safe/tickets"


def badge(status: str) -> str:
    color = TICKET_STATUS_COLORS.get(status, 1)
    return f'<span class="badge s{color}">{escape(status)}</span>'


def cut(value, width: int) -> str:
    # quá rộng thì hiện "...", rê chuột vào một lúc sẽ hiện đủ nội dung
    text = escape(value or "")
    return (f'<div style="max-width:{width}px;white-space:nowrap;overflow:hidden;'
            f'text-overflow:ellipsis" title="{text}">{text}</div>')


def form_fields(t=None) -> str:
    def value(name):
        return getattr(t, name) if t else ""

    def field(name, label):
        return input_field(name, label, value(name))

    def select_box(name, label, values, default):
        return select_field(name, label, values, value(name) or default)

    return (
        input_field("title", "Tiêu đề *", value("title"), css="full", attrs="required")
        + field("requester", "Người yêu cầu")
        + field("phone", "Số điện thoại")
        + field("ma_tb", "Mã thuê bao")
        + field("fiber", "Tài khoản Fiber")
        + field("province", "Tỉnh")
        + field("source", "Nguồn")
        + select_box("type", "Phân loại", TICKET_TYPES, "Thường")
        + select_box("priority", "Ưu tiên", TICKET_PRIORITIES, "Thường")
        + select_box("status", "Trạng thái", TICKET_STATUSES, "In Progress")
        + field("supporter", "Người hỗ trợ")
        + textarea_field("note", "Nội dung, ghi chú", value("note"), css="full")
    )


def _handle_domain_error(exc: Exception):
    if isinstance(exc, NotFoundError):
        raise HTTPException(404, str(exc))
    if isinstance(exc, ValidationError):
        raise HTTPException(400, exc.detail)
    raise exc


@router.get(URL, response_class=HTMLResponse)
def ticket_list(status: str = "", q: str = "", p: int = 1, deleted: int = 0):
    counts, total, pages, p, tickets = list_tickets(status, q, p, deleted)

    def link(number, label):
        query = urlencode({"status": status, "q": q, "deleted": deleted, "p": number})
        return button(label, "ghost", href=f"{URL}?{escape(query)}", small=True)

    def chip(value, label, count):
        active = value == status and not deleted
        href = f"{URL}?{urlencode({'status': value})}"
        if not value:
            return button(f"{label} <b>{count}</b>", "primary" if active else "ghost", href=href)
        # dùng đúng class nhãn màu của bảng để hai nơi luôn cùng màu
        ring = "box-shadow:0 0 0 2px currentColor;" if active else ""
        return (f'<a class="badge s{TICKET_STATUS_COLORS[value]}" href="{href}" style="{ring}display:inline-flex;'
                f'align-items:center;gap:8px;height:32px;padding:0 16px;border-radius:999px;'
                f'font-size:14px;font-weight:600;text-decoration:none">{label} <span>{count}</span></a>')

    stats = chip("", "Tất cả", sum(counts.values())) + "".join(
        chip(v, v, counts.get(v, 0)) for v in TICKET_STATUSES)

    def status_box(t):
        # đổi là lưu ngay; rời khỏi Done thì hỏi lại vì sẽ mất ngày hoàn thành
        ask = ("if(!confirm('Mở lại ticket sẽ xóa ngày hoàn thành. Tiếp tục?'))"
               "{this.form.reset();return}") if t.status == "Done" else ""
        return (f'<form method="post" action="{URL}/{t.id}/status" style="margin:0">'
                f'<input type="hidden" name="back_status" value="{escape(status)}">'
                f'<input type="hidden" name="q" value="{escape(q)}">'
                f'<input type="hidden" name="p" value="{p}">'
                f'<select name="status" class="badge s{TICKET_STATUS_COLORS.get(t.status, 1)}" '
                f'style="appearance:none;border:0;width:auto;margin:0;padding:4px 12px;'
                f'border-radius:999px;font-size:13px;cursor:pointer;text-align:center" '
                f'onchange="{ask}this.form.submit()">'
                f'{options(TICKET_STATUSES, t.status)}</select></form>')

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
    trash = (button("Về danh sách", "ghost", href=URL) if deleted
             else button("Ticket đã xóa", "ghost", href=f"{URL}?deleted=1"))
    export_url = escape(URL + "-export?" + urlencode({"status": status, "q": q, "deleted": deleted}))

    body = f"""
<style>#bulk[hidden]{{display:none!important}} #scroll th{{position:sticky;top:0;z-index:1;background:#f8f9fc}} tr.row{{cursor:pointer}} tr.row:hover td{{background:#e8edff}}</style>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-bottom:8px">
  <div class="btn-group">{stats}</div>
  <span style="flex:1"></span>
  {trash}
  {button("Xuất Excel", "ghost", href=export_url)}
  {button("+ Tạo ticket", attrs="type='button' onclick=\"document.getElementById('new').showModal()\"")}
</div>
<dialog id="new">
<h2>Tạo ticket</h2>
<form method="post" class="grid">
  {form_fields()}
  <div class="full bar">
    {button("Lưu")}
    {button("Hủy", "ghost", attrs="formmethod='dialog' formnovalidate")}
  </div>
</form>
</dialog>
<form id="bulk" method="post" action="{URL}-bulk" class="bar" hidden onsubmit="return checkBulk()">
  <b id="count"></b>
  <input type="hidden" name="back_status" value="{escape(status)}">
  <input type="hidden" name="q" value="{escape(q)}">
  <input type="hidden" name="p" value="{p}">
  {select_field("status", values=TICKET_STATUSES, placeholder="Chọn trạng thái mới",
                attrs="required style='width:auto'")}
  {button("Đổi trạng thái")}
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


@router.get(URL + "-export")
def export(status: str = "", q: str = "", deleted: int = 0):
    content, filename = export_tickets_excel(status, q, deleted)
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(URL)
def create(title: str = Form(...), requester: str = Form(""), phone: str = Form(""),
           ma_tb: str = Form(""), fiber: str = Form(""), province: str = Form(""),
           source: str = Form(""), type: str = Form("Thường"),
           priority: str = Form("Thường"), status: str = Form("In Progress"),
           supporter: str = Form(""), note: str = Form("")):
    try:
        data = validate_ticket_data(title, requester, phone, ma_tb, fiber, province,
                                    source, type, priority, status, supporter, note)
    except ValidationError as exc:
        _handle_domain_error(exc)
    ticket_id = create_ticket(data)
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)


@router.get(URL + "/{ticket_id}", response_class=HTMLResponse)
def detail(ticket_id: int, edit: int = 0):
    try:
        t, messages = get_ticket_detail(ticket_id)
    except NotFoundError as exc:
        _handle_domain_error(exc)

    chat = "".join(
        f'<p><b>{escape(m.sender_name or m.sender_id)}</b> '
        f'{m.sent_at.astimezone():%d/%m %H:%M}<br>{escape(m.content)}</p>'
        for m in messages
    ) or "<p>Chưa có tin nhắn.</p>"

    times = f"Tạo lúc {t.created_at.astimezone():%d/%m/%Y %H:%M}"
    if t.completed_at:
        times += f", hoàn thành {t.completed_at.astimezone():%d/%m/%Y %H:%M}"

    view_url = f"{URL}/{t.id}"
    if edit and not t.deleted_at:
        left_body = f"""<form method="post" action="{view_url}" class="grid" id="edit" style="max-width:none">
  {form_fields(t)}
</form>"""
        left_foot = f"""<div style="display:flex;gap:10px;align-items:center">
  {button("Lưu", attrs="form='edit'")}
  {button("Hủy", "ghost", href=view_url)}
</div>"""
    else:
        def item(label, value, wide=False):
            span = "grid-column:1/-1;" if wide else ""
            return (f'<div style="{span}min-width:0"><div style="font-size:13px;color:#6b728e">{label}</div>'
                    f'<div style="white-space:pre-wrap;overflow-wrap:anywhere;margin-top:2px">'
                    f'{escape(value) if value else "—"}</div></div>')

        info = "".join([
            item("Tiêu đề", t.title, wide=True),
            item("Người yêu cầu", t.requester), item("Số điện thoại", t.phone),
            item("Mã thuê bao", t.ma_tb), item("Tài khoản Fiber", t.fiber),
            item("Tỉnh", t.province), item("Nguồn", t.source),
            item("Phân loại", t.type), item("Ưu tiên", t.priority),
            item("Người hỗ trợ", t.supporter), item("Nội dung, ghi chú", t.note, wide=True),
        ])
        left_body = f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:18px 28px">{info}</div>'
        if t.deleted_at:
            left_foot = (f'<div style="display:flex;gap:12px;align-items:center"><b>Ticket này đã xóa.</b>'
                         f'<form method="post" action="{view_url}/restore" style="margin:0">{button("Khôi phục")}</form></div>')
        else:
            left_foot = f"""<div style="display:flex;gap:12px;align-items:center">
  {button("Sửa", href=view_url + "?edit=1")}
  <form method="post" action="{view_url}/delete" style="margin:0"
        onsubmit="return confirm('Xóa ticket này?')">{button("Xóa ticket", "danger")}</form>
</div>"""

    body = f"""
<style>
  .detail-split{{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(320px,1fr);gap:16px;min-height:0}}
  .panel{{background:#fff;border:1px solid #d5d9e6;border-radius:14px;display:flex;flex-direction:column;min-height:0;overflow:hidden;box-shadow:0 2px 8px rgba(20,30,80,.04)}}
  .panel-head{{padding:14px 20px;border-bottom:1px solid #e6e9f2;font-weight:600;font-size:15px;background:#f8f9fc;flex:none}}
  .panel-body{{padding:18px 20px;flex:1;overflow:auto;min-height:0}}
  .panel-foot{{padding:12px 20px;border-top:1px solid #e6e9f2;background:#f8f9fc;flex:none}}
  @media (max-width:900px){{.detail-split{{grid-template-columns:1fr;height:auto!important}}.panel-body{{overflow:visible}}}}
</style>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-bottom:12px">
  {button("← Danh sách", "ghost", href=URL)}
  {badge(t.status)}
  <span style="color:#525c7a;font-size:14px">{times}</span>
</div>
<div id="detail-split" class="detail-split">
  <section class="panel">
    <div class="panel-head">Thông tin ticket</div>
    <div class="panel-body">{left_body}</div>
    <div class="panel-foot">{left_foot}</div>
  </section>
  <section class="panel">
    <div class="panel-head">Tin nhắn</div>
    <div class="panel-body">{chat}</div>
  </section>
</div>
<script>
function fitDetail() {{
  const box = document.getElementById('detail-split');
  if (window.innerWidth <= 900) {{ box.style.height = 'auto'; return; }}
  const main = document.querySelector('main');
  const padBottom = parseFloat(getComputedStyle(main).paddingBottom) || 0;
  const top = box.getBoundingClientRect().top;
  box.style.height = Math.max(320, window.innerHeight - top - padBottom) + 'px';
}}
window.addEventListener('resize', fitDetail);
window.addEventListener('load', fitDetail);
fitDetail();
</script>"""
    return page(t.code or "Ticket", body, "family-safe", "tickets")


@router.post(URL + "/{ticket_id}")
def update(ticket_id: int, title: str = Form(...), requester: str = Form(""),
           phone: str = Form(""), ma_tb: str = Form(""), fiber: str = Form(""),
           province: str = Form(""), source: str = Form(""), type: str = Form(...),
           priority: str = Form(...), status: str = Form(...),
           supporter: str = Form(""), note: str = Form("")):
    try:
        data = validate_ticket_data(title, requester, phone, ma_tb, fiber, province,
                                    source, type, priority, status, supporter, note)
        update_ticket(ticket_id, data)
    except (NotFoundError, ValidationError) as exc:
        _handle_domain_error(exc)
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)


@router.post(URL + "/{ticket_id}/status")
def change_status(ticket_id: int, status: str = Form(...), back_status: str = Form(""),
                  q: str = Form(""), p: int = Form(1)):
    try:
        change_ticket_status(ticket_id, status)
    except (NotFoundError, ValidationError) as exc:
        _handle_domain_error(exc)
    query = urlencode({"status": back_status, "q": q, "p": p})
    return RedirectResponse(f"{URL}?{query}", status_code=303)


@router.post(URL + "-bulk")
def change_many(status: str = Form(...), ids: list[int] = Form([]),
                back_status: str = Form(""), q: str = Form(""), p: int = Form(1)):
    try:
        bulk_change_status(ids, status)
    except ValidationError as exc:
        _handle_domain_error(exc)
    query = urlencode({"status": back_status, "q": q, "p": p})
    return RedirectResponse(f"{URL}?{query}", status_code=303)


@router.post(URL + "/{ticket_id}/delete")
def delete(ticket_id: int):
    try:
        delete_ticket(ticket_id)
    except NotFoundError as exc:
        _handle_domain_error(exc)
    return RedirectResponse(URL, status_code=303)


@router.post(URL + "/{ticket_id}/restore")
def restore(ticket_id: int):
    try:
        restore_ticket(ticket_id)
    except NotFoundError as exc:
        _handle_domain_error(exc)
    return RedirectResponse(f"{URL}/{ticket_id}", status_code=303)
