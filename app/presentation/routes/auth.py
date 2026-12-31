from html import escape

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.application.auth.service import authenticate_user
from app.presentation.layout import button

router = APIRouter()


def login_page(error: str = "", username: str = "", status: int = 200) -> HTMLResponse:
    message = f'<p class="error">{error}</p>' if error else ""
    html = f"""<!doctype html>
<html lang="vi">
<head><meta charset="utf-8"><title>Đăng nhập</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/style.css?v=3">
<link rel="stylesheet" href="/static/button.css?v=1"></head>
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
  {button("Đăng nhập")}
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
    result = authenticate_user(username, password)
    if not result.ok:
        return login_page(result.error, result.username, result.status_code)

    request.session.clear()
    request.session["user"] = result.username
    request.session["name"] = result.full_name
    return RedirectResponse("/", status_code=303)


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)
