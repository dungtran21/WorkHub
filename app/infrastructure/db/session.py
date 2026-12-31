from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.domain.services import SERVICES
from app.infrastructure.config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True)


def engine_for(service: str):
    if service not in SERVICES:
        raise ValueError(f"Dịch vụ không hợp lệ: {service}")
    return engine.execution_options(schema_translate_map={None: service})


def session_for(service: str) -> Session:
    return Session(engine_for(service))
