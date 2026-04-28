from app.db.db import get_async_db
from app.models.user import User as UserModel, UserRole
from app.schema.user import User as UserSchema, UserCreate, CreateTokenForUser, UserProfile, UpdateUser, UpgradeUser, ChangePassword
from app.schema.token import TokenResponse
from app.auth import hashed_password, is_user_admin, verify_password, create_access_token, create_refresh_token, get_refresh_token_from_cookie_or_header, decode_token, get_current_user
from app.config import settings


import os
import shutil
from fastapi import APIRouter, Depends, Request, Response, status, HTTPException, Body, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID, uuid4
from sqlalchemy import select
from typing import List, Optional

router = APIRouter(
    prefix="/api/users",
    tags=["users"],
)


ALLOWED_EXTENSIONS = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 МБ
UPLOAD_DIR = "static/avatars"


@router.get("/profile", response_model=UserProfile, status_code=status.HTTP_200_OK)
async def read_profile_current_user(user: UserModel = Depends(get_current_user)):
    return UserProfile(
        fio=user.fio,
        role=user.role,
        image_url=user.image_url,
        department=user.department,
        position=user.position
    )


@router.post("/profile/avatar", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
async def upload_avatar(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
    file: UploadFile = File(...),
):
    # проверка типа файла
    if file.content_type not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Допустимые форматы: JPEG, PNG, WEBP"
        )

    # проверка размера файла
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Файл слишком большой. Максимум 5 МБ"
        )

    # создаём папку если не существует
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    # удаляем старую аватарку если есть
    if current_user.image_url and current_user.image_url != "default_avatar.png":
        old_path = os.path.join(UPLOAD_DIR, current_user.image_url)
        if os.path.exists(old_path):
            os.remove(old_path)

    # генерируем уникальное имя файла
    extension = file.filename.split(".")[-1] # type: ignore
    new_filename = f"{uuid4()}.{extension}"
    file_path = os.path.join(UPLOAD_DIR, new_filename)

    # сохраняем файл
    with open(file_path, "wb") as buffer:
        buffer.write(contents)

    # обновляем в БД
    current_user.image_url = new_filename
    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)

    return UserProfile(
        fio=current_user.fio,
        role=current_user.role,
        image_url=current_user.image_url,
        department=current_user.department,
        position=current_user.position
    )

@router.patch("/profile", response_model=UserProfile, status_code=status.HTTP_200_OK)
async def update_user_info(
    update_user: UpdateUser,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    # stmt = await db.execute(select(UserModel).where(UserModel.id == current_user.id, UserModel.email == current_user.email))

    # expired_user = stmt.scalar_one_or_none()

    # if not expired_user or expired_user is None:
    #     raise HTTPException(
    #         status_code=status.HTTP_404_NOT_FOUND,
    #         detail="Пользователь не существует!"
    #     )

    if update_user.fio is not None:
        current_user.fio = update_user.fio

    if update_user.department is not None:
        current_user.department = update_user.department

    if update_user.position is not None:
        current_user.position = update_user.position

    # current_user = UserModel(
    #     fio=update_user.fio,
    #     image_url=update_user.image_url,
    #     department=update_user.department,
    #     position=update_user.position
    # )

    # db.add(current_user)

    await db.commit()
    await db.refresh(current_user)

    return UserProfile(
        fio=current_user.fio,
        role=current_user.role,
        image_url=current_user.image_url,
        department=current_user.department,
        position=current_user.position
    )


@router.patch("/profile/password", response_model=UserSchema, status_code=status.HTTP_200_OK)
async def create_new_password(
    change_ps: ChangePassword = Body(),
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    if not verify_password(change_ps.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Введён неправильный старый пароль!"
        )
    
    if change_ps.new_password != change_ps.new_password_confirm:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="New password and confirm new password is not equal!",
        )


    current_user.hashed_password = hashed_password(change_ps.new_password)

    await db.commit()
    await db.refresh(current_user)

    return current_user


@router.delete("/profile/avatar", status_code=status.HTTP_204_NO_CONTENT)
async def delete_avatar(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    if current_user.image_url and current_user.image_url != "default_avatar.png":
        old_path = os.path.join(UPLOAD_DIR, current_user.image_url)
        if os.path.exists(old_path):
            os.remove(old_path)

    current_user.image_url = "default_avatar.png"

    await db.commit()
    await db.refresh(current_user)

    # return UserProfile(
    #     fio=current_user.fio,
    #     role=current_user.role,
    #     image_url=current_user.image_url,
    #     department=current_user.department,
    #     position=current_user.position
    # )



@router.post("/register", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def create_user(
    # current_user: UserModel = Depends(is_user_admin),
    db: AsyncSession = Depends(get_async_db), 
    create_user: UserCreate = Body()
):
    stmt = await db.execute(select(UserModel).where(UserModel.email == create_user.email))

    existing_user = stmt.scalar_one_or_none()

    if existing_user or existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь с такой почтой уже существует!"
        )
    
    new_user = UserModel(
        fio=create_user.fio,
        email=create_user.email.strip().lower(),
        hashed_password=hashed_password(create_user.password),
        role=create_user.role,
        is_active=create_user.is_active
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(response: Response, data: CreateTokenForUser = Body(), db: AsyncSession = Depends(get_async_db)):
    stmt = await db.execute(select(UserModel).where(UserModel.email == data.email.strip().lower()))

    user = stmt.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль!"
        )
    
    # if user.role == UserRole.GUEST:
    #     raise HTTPException(
    #         status_code=status.HTTP_403_FORBIDDEN,
    #         detail="Пользователь является гостем и не зарегистрирован в системе!"
    #     )
    
    if not user.is_active or user.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь неактивен или был заблокирован администратором!"
        )
    
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role, "email": user.email}
    )

    refresh_token = create_refresh_token(
        data={"sub": str(user.id)},
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=60 * 60 * 24 * settings.JWT_REFRESH_DAYS
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=60 * 60 * 24 * settings.JWT_REFRESH_DAYS
    )

    return TokenResponse(
        access_token=access_token,
        role=user.role,
        fio=user.fio,
        user_id=UUID(str(user.id))
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    current_user: UserModel = Depends(get_current_user)
):
    response.delete_cookie(
        key="access_token",
        samesite=settings.COOKIE_SAMESITE,
        secure=settings.COOKIE_SECURE
    )

    response.delete_cookie(
        key="refresh_token",
        samesite=settings.COOKIE_SAMESITE,
        secure=settings.COOKIE_SECURE
    )

@router.post("/refresh", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def refresh_token9(
    token: Optional[str] = Depends(get_refresh_token_from_cookie_or_header),
    db: AsyncSession = Depends(get_async_db),
):

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh токен не найден!"
        )
    
    payload = decode_token(token)

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный тип токена!",
        ) 
    
    try:
        user_id = UUID(str(payload.get("sub")))
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный subject в токене!",
        )
    
    user = await db.get(UserModel, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден!",
        )    
    

    if not user.is_active or user.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь неактивен или был заблокирован администратором!"
        )

    if user.role == UserRole.GUEST:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь является гостем и не зарегистрирован в системе!"
        )
        
    new_access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role, "email": user.email}
    )

    return TokenResponse(
        access_token=new_access_token,
        role=user.role,
        fio=user.fio,
        user_id=UUID(str(user_id))
    )


@router.delete("/delete_user", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    # stmt = await db.execute(select(UserModel).where(UserModel.id == current_user.id, UserModel.email == current_user.email, UserModel.is_active == True))

    # expired_user = stmt.scalar_one_or_none()

    # if not expired_user or expired_user is None:
    #     raise HTTPException(
    #         status_code=status.HTTP_401_UNAUTHORIZED,
    #         detail="Пользователь не найден или не авторизован! Попробуйте авторизироваться!",
    #     )

    if current_user.image_url and current_user.image_url != "default_avatar.png":
        avatar_path = f"/app/static/avatars/{current_user.image_url}"
        if os.path.exists(avatar_path):
            os.remove(avatar_path)

    await db.delete(current_user)
    await db.commit()
