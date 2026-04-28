from typing import List
from app.auth import get_current_user, is_user_admin
from app.db.db import get_async_db
from app.models.user import User as UserModel
from app.models.chat import Chat as ChatModel
from app.models.message import Message as MessageModel
from app.schema.message import Message as MessageResponse, CreateMessage, UpdateMessage


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID


router = APIRouter(
    prefix="/api/messages",
    tags=["messages"]
)


@router.get("/message_info/{message_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def read_message_by_id(
    message_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = await db.execute(select(MessageModel).where(MessageModel.id == message_id, MessageModel.user_id == current_user.id))

    expired_message = stmt.scalar_one_or_none()

    if not expired_message or expired_message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Сообщение с ID={message_id} не найдено!"
        )
    
    return expired_message


@router.get("/messages_info", response_model=List[MessageResponse], status_code=status.HTTP_200_OK)
async def read_list_of_messages(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = await db.execute(select(MessageModel).where(MessageModel.user_id == current_user.id))

    expired_messages = stmt.scalars()

    if expired_messages == [] or expired_messages is None or not expired_messages:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Сообщений от пользователя с ID={current_user.id} не найдено или сообщений нет!"
        )
    
    return expired_messages

@router.post("/new_message", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_message(
    new_message: CreateMessage,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    if new_message.text is None and new_message.file_url is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Сообщение не может быть пустым!"
        )
    
    if new_message.text is None and new_message.file_url is not None:
        message = MessageModel(
            file_url=new_message.file_url,
            file_type=new_message.file_type,
            file_size=new_message.file_size,
            file_name=new_message.file_name,
        )

        db.add(message)
        await db.commit()
        await db.refresh(message)

        return message
    
    if new_message.file_url is None and new_message.text is not None:
        message = MessageModel(
            text=new_message.text,
        )

        db.add(message)
        await db.commit()
        await db.refresh(message)

        return message
    

@router.put("/{message_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def update_message(
    message_id: UUID,
    upd_message: UpdateMessage,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = await db.execute(select(MessageModel).where(MessageModel.id == message_id))

    expired_message = stmt.scalar_one_or_none()

    if not expired_message or expired_message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Сообщение с ID={message_id} не найдено или было удалено!",
        )  
    

    if upd_message.new_text is None:
        if upd_message.new_file_url is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Новое сообщение не может быть пустым!",
            )
        
        expired_message.file_url = upd_message.new_file_url

        if upd_message.new_file_type is not None:
            expired_message.file_type = upd_message.new_file_type
        expired_message.file_name = upd_message.new_file_name
        expired_message.file_size = upd_message.new_file_size