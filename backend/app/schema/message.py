from app.models.message import FileType


from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional


class CreateMessage(BaseModel):
    text: Optional[str]

    file_url: Optional[str]
    file_name: Optional[str]
    file_size: Optional[int]
    file_type: Optional[FileType]

    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    text: Optional[str]

    file_url: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    file_type: Optional[FileType] = None

    # user_id: UUID
    # chat_id: UUID

    model_config = ConfigDict(from_attributes=True)

class UpdateMessage(BaseModel):
    new_text: Optional[str]

    new_file_url: Optional[str]
    new_file_name: Optional[str]
    new_file_size: Optional[int]
    new_file_type: Optional[FileType]

    model_config = ConfigDict(from_attributes=True)