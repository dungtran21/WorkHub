import hashlib
import hmac
import os
import time
from html import escape

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.core.db import engine

router = APIRouter()
MAX_FAILS, LOCK_SECONDS = 5, 300
FAILS = {}  # tên đăng nhập -> (số lần sai, lúc sai gần nhất)


class AuthBase(DeclarativeBase):
    pass


class User(AuthBase):
    __tablename__ = "users"
    __table_args__ = {"schema": "public"}

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    full_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(200))


def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password, stored):
    salt = bytes.fromhex(stored.split(":")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


def login_page(error="", username="", status=200):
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
    count, last = FAILS.get(name, (0, 0))
    if count >= MAX_FAILS:
        if time.monotonic() - last < LOCK_SECONDS:
            return login_page("Sai quá nhiều lần. Thử lại sau 5 phút.", name, 429)
        count = 0

    with Session(engine) as session:
        user = session.scalar(select(User).where(User.username == name))
    if user is None or not verify_password(password, user.password_hash):
        FAILS[name] = (count + 1, time.monotonic())
        return login_page("Sai tên đăng nhập hoặc mật khẩu.", name, 401)

    FAILS.pop(name, None)
    request.session.clear()
    request.session["user"] = user.username
    request.session["name"] = user.full_name
    return RedirectResponse("/", status_code=303)


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)