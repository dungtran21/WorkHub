from sqlalchemy import select

from app.infrastructure.db.models.common import Channel, Message
from app.infrastructure.db.session import session_for


def save_message(thread_id, thread_name, thread_type, message_id,
                 sender_id, sender_name, raw_message, message_type, media_url) -> str:
    if message_type not in ("text", "image"):
        return "skipped"
    with session_for("family_safe") as session:
        channel = session.scalar(select(Channel).where(
            Channel.platform == "zalo", Channel.external_id == thread_id))
        if channel is None:
            channel = Channel(platform="zalo", external_id=thread_id, name=thread_name[:200],
                              kind="group" if thread_type == "group" else "private")
            session.add(channel)
            session.flush()
        if not channel.is_followed:
            return "ignored"
        if session.scalar(select(Message.id).where(
                Message.channel_id == channel.id, Message.external_id == message_id)):
            return "duplicate"
        is_image = message_type == "image"
        session.add(Message(
            channel_id=channel.id, external_id=message_id, sender_id=sender_id,
            sender_name=sender_name[:200],
            content="[Hình ảnh]" if is_image else raw_message,
            image_url=media_url if is_image else None))
        session.commit()
        return "saved"