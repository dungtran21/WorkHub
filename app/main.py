from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import SECRET_KEY, SESSION_MAX_AGE
from app.services.routers import SERVICE_ROUTERS
from app.web.auth import router as auth_router
from app.web.pages import router as pages_router

app = FastAPI(title="Work Hub")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

app.include_router(auth_router)
for router in SERVICE_ROUTERS:
    app.include_router(router)
app.include_router(pages_router)


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    public = path in ("/login", "/health") or path.startswith("/static/")
    if not public and not request.session.get("user"):
        return RedirectResponse("/login", status_code=303)
    return await call_next(request)


# phải đặt SAU require_login
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    max_age=SESSION_MAX_AGE,
    same_site="lax",
)