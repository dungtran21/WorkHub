from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.common import Base


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str | None] = mapped_column(String(20), unique=True)
    channel_id: Mapped[int | None] = mapped_column(ForeignKey("channels.id"))
    title: Mapped[str] = mapped_column(Text)
    requester: Mapped[str | None] = mapped_column(Text)
    sender_id: Mapped[str | None] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(Text)
    type: Mapped[str] = mapped_column(String(20), default="Thường")
    priority: Mapped[str] = mapped_column(String(20), default="Thường")
    status: Mapped[str] = mapped_column(String(20), default="Submitted")
    note: Mapped[str | None] = mapped_column(Text)
    supporter: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source: Mapped[str | None] = mapped_column(Text)
    ma_tb: Mapped[str | None] = mapped_column(Text)
    fiber: Mapped[str | None] = mapped_column(Text)
    province: Mapped[str | None] = mapped_column(Text)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TicketMessage(Base):
    __tablename__ = "ticket_messages"

    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id"), primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"))


TABLES = [Ticket, TicketMessage]
