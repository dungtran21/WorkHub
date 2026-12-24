import os

from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)

SERVICES = ("family_safe", "s_defender")


def engine_for(service):
    if service not in SERVICES:
        raise ValueError(f"Dịch vụ không hợp lệ: {service}")
    return engine.execution_options(schema_translate_map={None: service})