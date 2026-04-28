from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime


class CreateChat(BaseModel):
    id: UUID
    name: str = Field(default="work-chat", min_length=3, max_length=20)

    model_config = {"from_attributes": True}

class UpdateChat(BaseModel):
    name: str


class Chat(BaseModel):
    id: UUID
    name: str
    created_at: datetime
    is_active: bool
