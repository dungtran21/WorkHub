import hmac

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from app.application.family_safe.message_service import save_message
from app.infrastructure.config import INGEST_KEY

router = APIRouter()


class ZaloMessage(BaseModel):
    thread_id: str
    thread_name: str
    thread_type: str
    message_id: str
    sender_id: str
    sender_name: str
    raw_message: str
    message_type: str = "text"
    media_url: str = ""


@router.post("/api/zalo/messages")
def receive(msg: ZaloMessage, x_api_key: str = Header("")):
    if not INGEST_KEY or not hmac.compare_digest(x_api_key.encode(), INGEST_KEY.encode()):
        raise HTTPException(401, "Sai khóa")
    return {"result": save_message(**msg.model_dump())}