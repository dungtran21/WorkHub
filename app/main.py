from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.core.db import engine
from app.core.ui import SERVICE_INFO, page
from app.s_defender.revenue import router as revenue_router
from app.family_safe.tickets import router as tickets_router

import os

from fastapi import Request
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from app.core.auth import router as auth_router

app = FastAPI(title="Work Hub")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(revenue_router)
app.include_router(tickets_router)
app.include_router(auth_router)


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    public = path in ("/login", "/health") or path.startswith("/static/")
    if not public and not request.session.get("user"):
        return RedirectResponse("/login", status_code=303)
    return await call_next(request)


# phải đặt SAU require_login
app.add_middleware(SessionMiddleware, secret_key=os.environ["SECRET_KEY"],
                   max_age=12 * 3600, same_site="lax")


def cards(items):
    links = "".join(f'<a class="card" href="{url}">{label}</a>' for url, label in items)
    return f'<div class="cards">{links}</div>'


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("select 1"))
    return {"web": "ok", "database": "ok"}


@app.get("/", response_class=HTMLResponse)
def home():
    items = [(f"/{slug}", info["name"]) for slug, info in SERVICE_INFO.items()]
    return page("Chọn dịch vụ", cards(items))


@app.get("/{slug}", response_class=HTMLResponse)
def service_home(slug: str):
    if slug not in SERVICE_INFO:
        raise HTTPException(404, "Không có dịch vụ này")
    items = [(f"/{slug}/{key}", label) for key, label in SERVICE_INFO[slug]["menu"].items()]
    return page("Tổng quan", cards(items), slug)


@app.get("/{slug}/{section}", response_class=HTMLResponse)
def section_page(slug: str, section: str):
    info = SERVICE_INFO.get(slug)
    if info is None or section not in info["menu"]:
        raise HTTPException(404, "Không có trang này")
    return page(info["menu"][section], "<p>Đang xây dựng.</p>", slug, section)