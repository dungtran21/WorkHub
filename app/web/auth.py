from html import escape

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import engine
from app.core.models import User
from app.core.security import clear_failures, is_locked, record_failure, verify_password

router = APIRouter()


def login_page(error: str = "", username: str = "", status: int = 200) -> HTMLResponse:
    message = f'<p class="error">{error}</p>' if error else ""
    html = f"""<!doctype html>
<html lang="vi">
<head><meta charset="utf-8"><title>Đăng nhập</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/style.css?v=3"></head>
<body class="login">
<form method="post" action="/login" class="login-box">
  <h1>Work Hub</h1>
  <p>Family Safe &amp; S-Defender</p>
  {message}
  <label>Tên đăng nhập
    <input name="username" value="{escape(username)}" autocomplete="username" required autofocus></label>
  <label>Mật khẩu
    <input type="password" name="password" id="pw" autocomplete="current-password" required></label>
  <label class="check">
    <input type="checkbox" onchange="pw.type = this.checked ? 'text' : 'password'"> Hiện mật khẩu</label>
  <button>Đăng nhập</button>
  <small>Quên mật khẩu? Liên hệ quản trị viên.</small>
</form>
</body>
</html>"""
    return HTMLResponse(html, status_code=status)


@router.get("/login")
def show_login():
    return login_page()


@router.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    name = username.strip().lower()
    if is_locked(name):
        return login_page("Sai quá nhiều lần. Thử lại sau 5 phút.", name, 429)

    with Session(engine) as session:
        user = session.scalar(select(User).where(User.username == name))
    if user is None or not verify_password(password, user.password_hash):
        record_failure(name)
        return login_page("Sai tên đăng nhập hoặc mật khẩu.", name, 401)

    clear_failures(name)
    request.session.clear()
    request.session["user"] = user.username
    request.session["name"] = user.full_name
    return RedirectResponse("/", status_code=303)


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)
