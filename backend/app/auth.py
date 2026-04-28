from app.db.db import get_async_db
from app.models.user import User as UserModel, UserRole
from app.config import settings

from uuid import UUID
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, status, Request, Cookie
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, OAuth2PasswordBearer
from passlib.context import CryptContext
from jose import JWTError, jwt, ExpiredSignatureError
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional


security = HTTPBearer(auto_error=False)


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# bearer_schemes = HTTPBearer(auto_error=False)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/users/refresh")

def hashed_password(password: str):
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str):
    return pwd_context.verify(plain_password, hashed_password)


def _get_secret_key():
    secret_key = settings.JWT_SECRET_KEY or settings.SECRET_KEY

    if not secret_key:
        raise RuntimeError(
            "JWT secret key is not configured."
        )
    
    return secret_key

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(tz=timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, _get_secret_key(), algorithm=settings.JWT_ALGORITHM)

def create_refresh_token(
        data: dict,
        # db: AsyncSession = Depends(get_async_db), 
    ):

    expire = datetime.now(tz=timezone.utc) + timedelta(days=settings.JWT_REFRESH_DAYS)

    to_encode = data.copy()

    to_encode.update({"exp": expire, "type": "refresh"})

    return jwt.encode(to_encode, _get_secret_key(), algorithm=settings.JWT_ALGORITHM)


def decode_token(some_token: str):
    try:
        return jwt.decode(token=some_token, key=_get_secret_key(), algorithms=[settings.JWT_ALGORITHM])
    
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The token has expired!"
        ) 

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The token has not valid!"
        )


async def get_access_token_from_cookie_or_header(
        request: Request,
        access_token: Optional[str] = Cookie(None, alias="access_token"),
    ):
    if access_token:
        return access_token
    
    auth_header = request.headers.get("Authorization")

    if auth_header and auth_header.startswith("Bearer"):
        return auth_header.split(" ")[1]
    
    return None

async def get_refresh_token_from_cookie_or_header(
        request: Request,
        refresh_token: Optional[str] = Cookie(None, alias="refresh_token"),
    ):
    if refresh_token:
        return refresh_token
    
    auth_header = request.headers.get("Authorization")

    if auth_header and auth_header.startswith("Bearer"):
        return auth_header.split(" ")[1]
    
    return None


async def get_current_user(
    token: Optional[str] = Depends(get_access_token_from_cookie_or_header),
    db: AsyncSession = Depends(get_async_db),
):
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Токен не предоставлен",
        )

    payload = decode_token(token)

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный тип токена!"
        )

    sub = payload.get("sub")
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token subject is missing."
        )
    
    try:
        user_id = UUID(str(sub))
    except (ValueError, TypeError) as exp:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token subject is invalid.",
        ) from exp
    
    user = await db.get(UserModel, user_id)

    if not user or not user.is_active or user.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User forbidden!"
        )
    
    return user

async def is_user_admin(  
        current_user: UserModel = Depends(get_current_user),
    ):

    if current_user is None or not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не прошел аутентификацию!",
        )
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Юзер не обладает правами администратора!",
        )
    
    return current_user
        