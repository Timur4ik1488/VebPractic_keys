from app.db.base import Base

import enum
from uuid import UUID, uuid4
from datetime import datetime
from sqlalchemy import Boolean, DateTime, String, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from typing import List, Optional, TYPE_CHECKING



if TYPE_CHECKING:
    from .chat import Chat
    from .message import Message
    from .chat_user import Chat_user_association #промежуточная таблица

class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    USER = "USER" #1 уровень доступа
    GUEST = "GUEST" #2 уровень доступа

class User(Base):
    __tablename__ = "users"
    #обязательные
    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, unique=True, default=uuid4)
    fio: Mapped[str] = mapped_column(nullable=False, default='guest')

    #регистрация
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), default=UserRole.GUEST, nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


    #карточка пользователя
    image_url: Mapped[Optional[str]] = mapped_column(nullable=True, default='default_avatar.png')
    department: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, unique=False, default='Department of DevOps')
    position: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=False, default='intern/student')


    #id чатов, в котроых пользователь состоит
    chats: Mapped[List["Chat"]] = relationship(
        "Chat",
        secondary="chats_users", #промежуточная таблица
        back_populates="users",
        # cascade="all, delete-orphan",
    )


    # список сообщений, которые пользователь отправил
    messages_of_user: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="Message.created_at.desc()"
    )

    