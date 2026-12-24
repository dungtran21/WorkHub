from sqlalchemy import inspect, text

from app.db import SERVICES, engine, engine_for
from app.models import Base, Channel, Message, MonthlyRevenue, Ticket, TicketMessage

COMMON = [Channel, Message]
EXTRA = {
    "family_safe": [Ticket, TicketMessage],
    "s_defender": [MonthlyRevenue],
}

for service in SERVICES:
    with engine.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {service}"))
    tables = [model.__table__ for model in COMMON + EXTRA[service]]
    Base.metadata.create_all(engine_for(service), tables=tables)
    print(service, inspect(engine).get_table_names(schema=service))