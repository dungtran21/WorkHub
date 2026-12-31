from html import escape

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from app.application.family_safe.channel_service import list_channels, set_followed
from app.domain.exceptions import NotFoundError
from app.presentation.layout import button, page

router = APIRouter()
URL = "/family-safe/channels"


@router.get(URL, response_class=HTMLResponse)
def channel_list():
    def toggle(c):
        label = "Tắt theo dõi" if c.is_followed else "Bật theo dõi"
        return (f'<form method="post" action="{URL}/{c.id}" style="margin:0">'
                f'<input type="hidden" name="followed" value="{int(not c.is_followed)}">'
                f'{button(label, "ghost", small=True)}</form>')

    rows = "".join(
        f'<tr><td>{escape(c.name)}</td>'
        f'<td>{"Nhóm" if c.kind == "group" else "Nhắn riêng"}</td>'
        f'<td>{"Đang theo dõi" if c.is_followed else "Đã tắt"}</td>'
        f'<td>{toggle(c)}</td></tr>'
        for c in list_channels()
    ) or '<tr><td colspan="4">Chưa có kênh nào</td></tr>'

    body = f"<table><tr><th>Kênh</th><th>Loại</th><th>Trạng thái</th><th></th></tr>{rows}</table>"
    return page("Kênh tin nhắn", body, "family-safe", "channels")


@router.post(URL + "/{channel_id}")
def toggle_channel(channel_id: int, followed: bool = Form(...)):
    try:
        set_followed(channel_id, followed)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc))
    return RedirectResponse(URL, status_code=303)