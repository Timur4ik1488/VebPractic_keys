import datetime
from app.db.base import Base

from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4
import enum
from datetime import datetime
from sqlalchemy import String, ForeignKey, Enum, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID


if TYPE_CHECKING:
    from .user import User
    from .chat import Chat



class FileType(str, enum.Enum):
    DOCX = "DOCX"
    XLS = "XLS" 
    PDF = "PDF" 
    PNG = "PNG"
    JPG = "JPG"

class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(
            "file_size IS NULL OR (file_size >= 0 AND file_size <= 20971520)",
            name="check_file_size"
        ),
    )

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True),primary_key=True, index=True, default=uuid4)
    text: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, unique=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    #данные для файлов
    file_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(nullable=True)
    file_type: Mapped[Optional[FileType]] = mapped_column(Enum(FileType, name="file_type"), nullable=True, index=True)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    chat_id: Mapped[UUID] = mapped_column(ForeignKey("chats.id", ondelete="CASCADE"), index=True, nullable=False)

    user: Mapped["User"] = relationship(
        "User",
        back_populates="messages_of_user"
    )

    chat: Mapped["Chat"] = relationship(
        "Chat",
        back_populates="messages_of_chat"
    )
