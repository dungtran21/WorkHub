from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from sqlalchemy import text

from app.db import engine

app = FastAPI(title="Work Hub")


@app.get("/", response_class=HTMLResponse)
def home():
    return "<h1>Work Hub đang chạy</h1>"


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("select 1"))
    return {"web": "ok", "database": "ok"}