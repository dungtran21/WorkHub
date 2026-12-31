from html import escape

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import text

from app.domain.services import SERVICE_INFO
from app.infrastructure.db.session import engine
from app.presentation.layout import cards, page

router = APIRouter()


@router.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("select 1"))
    return {"web": "ok", "database": "ok"}


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    links = "".join(
        f'<a class="choice {slug}" href="/{slug}">'
        f'<h2>{info["name"]}</h2><p>{info["note"]}</p><span>Vào quản lý →</span></a>'
        for slug, info in SERVICE_INFO.items()
    )
    name = escape(request.session.get("name", ""))
    return f"""<!doctype html>
<html lang="vi">
<head><meta charset="utf-8"><title>Chọn dịch vụ</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/style.css?v=20"></head>
<body class="home">
<header class="top">
  <b>Work Hub</b>
  <div><span>Xin chào, {name}</span><a href="/logout">Đăng xuất</a></div>
</header>
<main>
  <h1>Chọn dịch vụ</h1>
  <div class="choices">{links}</div>
</main>
<footer class="bottom">Work Hub · Quản lý dịch vụ VNPT Family Safe và S-Defender · Chỉ dùng nội bộ</footer>
</body>
</html>"""


@router.get("/{slug}", response_class=HTMLResponse)
def service_home(slug: str):
    if slug not in SERVICE_INFO:
        raise HTTPException(404, "Không có dịch vụ này")
    items = [(f"/{slug}/{key}", label) for key, label in SERVICE_INFO[slug]["menu"].items()]
    return page("Tổng quan", cards(items), slug)


@router.get("/{slug}/{section}", response_class=HTMLResponse)
def section_page(slug: str, section: str):
    info = SERVICE_INFO.get(slug)
    if info is None or section not in info["menu"]:
        raise HTTPException(404, "Không có trang này")
    return page(info["menu"][section], "<p>Đang xây dựng.</p>", slug, section)
