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
    prefix="/api/admin",
    tags=["admin"]
)


@router.get("/user_info/{user_id}", response_model=UserSchema, status_code=status.HTTP_200_OK)
async def read_info_by_user(user_id: UUID, current_user: UserModel = Depends(is_user_admin), db: AsyncSession = Depends(get_async_db)):
    
    stmt = await db.execute(
        select(UserModel)
        .where(
            UserModel.id == user_id,
            UserModel.is_active == True,
            UserModel.is_blocked == False,
        )
        .order_by(UserModel.created_at.desc())
    )

    user = stmt.scalar_one_or_none()

    if user is None or not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User is not found!",
        )

    return user


@router.get("/all_users", response_model=List[UserSchema], status_code=status.HTTP_200_OK)
async def read_list_of_users(current_user: UserModel = Depends(is_user_admin), db: AsyncSession = Depends(get_async_db)):
    
    stmt = await db.execute(select(UserModel).where(UserModel.is_active == True, UserModel.is_blocked == False)) #это типо чтобы админа не было видно среди пользователей. Интернет типо анонимен

    users = stmt.scalars().all()

    if users == [] or users is None or not users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="В системе не найдено пользователей!",
        )
    
    return users


@router.put("/upgrade_user/{user_id}", response_model=UserSchema, status_code=status.HTTP_200_OK)
async def upgrade_user_role(
    upgrade_usr: UpgradeUser,
    current_user: UserModel = Depends(is_user_admin),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = await db.execute(select(UserModel).where(UserModel.id == upgrade_usr.id, UserModel.is_active == True))

    expired_user = stmt.scalar_one_or_none()

    if not expired_user or expired_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID={upgrade_usr.id} не найден!"
        )
    
    if upgrade_usr.role is not None:
        expired_user.role = upgrade_usr.role

    await db.commit()
    await db.refresh(expired_user)

    return expired_user


@router.patch("/block_user/{user_id}", response_model=UserSchema, status_code=status.HTTP_200_OK)
async def block_user_by_id(
    user_id: UUID,
    current_user: UserModel = Depends(is_user_admin),
    db: AsyncSession = Depends(get_async_db)
):
    stmt = await db.execute(select(UserModel).where(UserModel.id == user_id, UserModel.is_active == True, UserModel.is_blocked == False))

    expired_user = stmt.scalar_one_or_none()

    if not expired_user or expired_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID={user_id} is not found!"
        )
    
    expired_user.is_blocked = True
    expired_user.is_active = False

    await db.commit()
    await db.refresh(expired_user)

    return expired_user


@router.patch("/unblock_user/{user_id}", response_model=UserSchema, status_code=status.HTTP_200_OK)
async def unblock_user_by_id(
    user_id: UUID,
    current_user: UserModel = Depends(is_user_admin),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = await db.execute(select(UserModel).where(UserModel.id == user_id, UserModel.is_active == False, UserModel.is_blocked == True))

    expired_user = stmt.scalar_one_or_none()

    if not expired_user or expired_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID={user_id} is not found or is not blocked!"
        )  
    
    expired_user.is_blocked = False
    expired_user.is_active = True

    await db.commit()
    await db.refresh(expired_user)

    return expired_user



# @router.delete("/delete_user/{user_id}", response_model=UserSchema, status_code=status.HTTP_200_OK)
# async def delete_user_by_id(
#     user_id: UUID,
#     current_user: UserModel = Depends(is_user_admin),
#     db: AsyncSession = Depends(get_async_db),
# ):
#     stmt = await db.execute(select(UserModel).where(UserModel.id == user_id, UserModel.is_active == True))

#     expired_user = stmt.scalar_one_or_none()

#     if not expired_user or expired_user is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail=f"Пользователя с ID={user_id} не существует!"
#         )
    
#     expired_user.is_active = False
#     expired_user.is_blocked = True
    
#     db.add(expired_user)

#     await db.commit()
#     await db.refresh(expired_user)

#     return expired_user