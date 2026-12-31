import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import inspect, text

from app.domain.services import SERVICES
from app.infrastructure.db.models.common import Base, Channel, Message
from app.infrastructure.db.models.family_safe import TABLES as FAMILY_SAFE_TABLES
from app.infrastructure.db.models.s_defender import TABLES as S_DEFENDER_TABLES
from app.infrastructure.db.session import engine, engine_for

COMMON = [Channel, Message]
EXTRA = {"family_safe": FAMILY_SAFE_TABLES, "s_defender": S_DEFENDER_TABLES}

for service in SERVICES:
    with engine.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {service}"))
    tables = [model.__table__ for model in COMMON + EXTRA[service]]
    Base.metadata.create_all(engine_for(service), tables=tables)
    print(service, inspect(engine).get_table_names(schema=service))
