from app.db.base import Base

from uuid import UUID, uuid4
from typing import List, TYPE_CHECKING
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Boolean, DateTime, String


if TYPE_CHECKING:
    from .user import User
    from .message import Message
    from .chat_user import Chat_user_association #промежуточная таблица


class Chat(Base):
    __tablename__ = "chats"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True),primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(30), nullable=False, index=True, default="Топовый чатик") #название чата
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


    #id пользователей, состоящих в чате
    users: Mapped[List["User"]] = relationship(
        "User",
        secondary="chats_users",
        back_populates="chats",
        # cascade="all, delete-orphan",
    )


    #список сообщений, которые сейчас находятся в чате
    messages_of_chat: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="chat",
        uselist=True,
        cascade="all, delete-orphan",
        order_by="Message.created_at.desc()",
    )


    