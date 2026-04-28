from app.db.base import Base

from uuid import UUID
from sqlalchemy import Column, ForeignKey, Table, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID

class Chat_user_association(Base):
    __tablename__ = "chats_users"
    __table_args__ = (
        UniqueConstraint("chat_id", "user_id", name="Special_unique_parametr"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False, primary_key=True)
    chat_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("chats.id", ondelete="CASCADE"), index=True, nullable=False)

# Chat_user_association = Table(
#     "chats_users",
#     Base.metadata,
#     Column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True),
#     Column(ForeignKey("chats.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
# )
