from datetime import datetime, timezone

from sqlalchemy import Integer, cast, func, or_, select

from app.domain.exceptions import NotFoundError, ValidationError
from app.domain.family_safe import (TICKET_PAGE_SIZE, TICKET_PRIORITIES,
                                    TICKET_STATUSES, TICKET_TYPES)
from app.infrastructure.db.models.common import Message
from app.infrastructure.db.models.family_safe import Ticket, TicketMessage
from app.infrastructure.db.session import session_for


def _next_code(session) -> str:
    # khóa để 2 người tạo cùng lúc không bị trùng mã; tự mở khóa khi commit
    session.execute(select(func.pg_advisory_xact_lock(2026)))
    last = session.scalar(
        select(func.max(cast(func.substring(Ticket.code, "[0-9]+$"), Integer)))
    )
    return f"VFS-{(last or 0) + 1}"


def _get_ticket(session, ticket_id: int) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise NotFoundError("Không có ticket này")
    return ticket


def _set_completed(ticket: Ticket) -> None:
    if ticket.status != "Done":
        ticket.completed_at = None
    elif ticket.completed_at is None:
        ticket.completed_at = datetime.now(timezone.utc)


def build_ticket_filters(status: str = "", q: str = "", deleted: int = 0) -> list:
    where = [Ticket.deleted_at.is_not(None) if deleted else Ticket.deleted_at.is_(None)]
    if status:
        where.append(Ticket.status == status)
    if q.strip():
        columns = (Ticket.code, Ticket.title, Ticket.requester, Ticket.phone,
                   Ticket.ma_tb, Ticket.fiber)
        where.append(or_(*[c.icontains(q.strip(), autoescape=True) for c in columns]))
    return where


def validate_ticket_data(
    title: str, requester: str = "", phone: str = "", ma_tb: str = "",
    fiber: str = "", province: str = "", source: str = "",
    type: str = "Thường", priority: str = "Thường", status: str = "In Progress",
    supporter: str = "", note: str = "",
) -> dict:
    if type not in TICKET_TYPES or priority not in TICKET_PRIORITIES or status not in TICKET_STATUSES:
        raise ValidationError("Giá trị không hợp lệ")
    if not title.strip():
        raise ValidationError("Thiếu tiêu đề")
    data = {
        "title": title.strip(),
        "type": type,
        "priority": priority,
        "status": status,
        "note": note.strip() or None,
        "supporter": supporter.strip()[:100] or None,
    }
    for name, raw in (("requester", requester), ("phone", phone), ("ma_tb", ma_tb),
                      ("fiber", fiber), ("province", province), ("source", source)):
        data[name] = raw.strip() or None
    return data


def list_tickets(status: str = "", q: str = "", page: int = 1, deleted: int = 0):
    where = build_ticket_filters(status, q, deleted)
    with session_for("family_safe") as session:
        counts = dict(session.execute(
            select(Ticket.status, func.count())
            .where(Ticket.deleted_at.is_(None))
            .group_by(Ticket.status)
        ).all())
        total = session.scalar(select(func.count()).select_from(Ticket).where(*where))
        pages = max(1, -(-total // TICKET_PAGE_SIZE))
        p = min(max(page, 1), pages)
        tickets = session.scalars(
            select(Ticket).where(*where)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .offset((p - 1) * TICKET_PAGE_SIZE).limit(TICKET_PAGE_SIZE)
        ).all()
    return counts, total, pages, p, tickets


def get_ticket_detail(ticket_id: int):
    with session_for("family_safe") as session:
        ticket = _get_ticket(session, ticket_id)
        messages = session.scalars(
            select(Message)
            .join(TicketMessage, TicketMessage.message_id == Message.id)
            .where(TicketMessage.ticket_id == ticket_id)
            .order_by(Message.sent_at)
        ).all()
    return ticket, messages


def create_ticket(data: dict) -> int:
    with session_for("family_safe") as session:
        ticket = Ticket(code=_next_code(session), **data)
        _set_completed(ticket)
        session.add(ticket)
        session.commit()
        return ticket.id


def update_ticket(ticket_id: int, data: dict) -> None:
    with session_for("family_safe") as session:
        ticket = _get_ticket(session, ticket_id)
        if ticket.deleted_at:
            raise ValidationError("Ticket đã xóa, hãy khôi phục trước")
        for name, val in data.items():
            setattr(ticket, name, val)
        _set_completed(ticket)
        session.commit()


def change_ticket_status(ticket_id: int, status: str) -> None:
    if status not in TICKET_STATUSES:
        raise ValidationError("Giá trị không hợp lệ")
    with session_for("family_safe") as session:
        ticket = _get_ticket(session, ticket_id)
        if ticket.deleted_at:
            raise ValidationError("Ticket đã xóa, hãy khôi phục trước")
        ticket.status = status
        _set_completed(ticket)
        session.commit()


def bulk_change_status(ids: list[int], status: str) -> None:
    if status not in TICKET_STATUSES:
        raise ValidationError("Giá trị không hợp lệ")
    with session_for("family_safe") as session:
        tickets = session.scalars(
            select(Ticket).where(Ticket.id.in_(ids), Ticket.deleted_at.is_(None))
        ).all()
        for ticket in tickets:
            ticket.status = status
            _set_completed(ticket)
        session.commit()


def delete_ticket(ticket_id: int) -> None:
    with session_for("family_safe") as session:
        _get_ticket(session, ticket_id).deleted_at = datetime.now(timezone.utc)
        session.commit()


def restore_ticket(ticket_id: int) -> None:
    with session_for("family_safe") as session:
        _get_ticket(session, ticket_id).deleted_at = None
        session.commit()
