from sqlalchemy import select

from app.domain.exceptions import NotFoundError
from app.infrastructure.db.models.common import Channel
from app.infrastructure.db.session import session_for


def list_channels():
    with session_for("family_safe") as session:
        return session.scalars(select(Channel).order_by(Channel.name)).all()


def set_followed(channel_id: int, followed: bool) -> None:
    with session_for("family_safe") as session:
        channel = session.get(Channel, channel_id)
        if channel is None:
            raise NotFoundError("Không có kênh này")
        channel.is_followed = followed
        session.commit()