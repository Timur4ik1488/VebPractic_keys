from app.models.user import UserRole


from pydantic import BaseModel, Field, EmailStr, ConfigDict
from uuid import UUID
from datetime import datetime


class UserCreate(BaseModel):
    fio: str = Field(default="guest", min_length=5, max_length=100)
    email: EmailStr
    password: str
    role: UserRole = Field(default=UserRole.GUEST)
    is_active: bool = True 

    model_config = {"from_attributes": True}


class UpgradeUser(BaseModel):
    id: UUID
    role: UserRole = Field(default=UserRole.GUEST)

    model_config = ConfigDict(from_attributes=True)


class UpdateUser(BaseModel):
    fio: str = Field(min_length=5, max_length=100)
    department: str | None = Field(min_length=5, max_length=200, default="Department of DevOps")
    position: str | None = Field(min_length=5, max_length=100, default="intern/student")

    model_config = ConfigDict(from_attributes=True)


class User(BaseModel):
    id: UUID
    fio: str
    email: EmailStr
    role: UserRole
    is_active: bool
    is_blocked: bool
    created_at: datetime
    image_url: str | None = None
    department: str | None = None
    position: str | None = None

    model_config = ConfigDict(from_attributes=True)

class UserProfile(BaseModel):
    fio: str
    role: UserRole
    image_url: str | None = None
    department: str | None = None
    position: str | None = None

    model_config = ConfigDict(from_attributes=True)

class CreateTokenForUser(BaseModel):
    email: EmailStr
    # fio: str = "guest"
    password: str

    model_config = ConfigDict(from_attributes=True)

class ChangePassword(BaseModel):
    old_password: str
    new_password: str
    new_password_confirm: str

    model_config = ConfigDict(from_attributes=True)
