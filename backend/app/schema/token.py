from app.models.user import UserRole

from pydantic import BaseModel
from uuid import UUID, uuid4


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole = UserRole.GUEST
    fio: str = "guest"
    user_id: UUID