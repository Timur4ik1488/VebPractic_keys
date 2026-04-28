from datetime import datetime, timezone
from app.models.chat import Chat as ChatModel
from app.models.user import User as UserModel, UserRole
from app.models.message import Message as MessageModel
from app.models.chat_user import Chat_user_association as Chat_user_model
from app.db.db import get_async_db
from app.schema.chat import CreateChat, Chat as ChatResponse, UpdateChat
from app.schema.message import Message as MessageSchema
from app.auth import get_current_user, is_user_admin
from app.auth import decode_token



from fastapi import APIRouter, Depends, Body, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Dict, List


router = APIRouter(
    prefix="/api/chats",
    tags=["chats"]
)


class ConnectioManager:
    def __init__(self) -> None:
        self.active_connection: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, chat_id: str):
        await websocket.accept()

        if chat_id not in self.active_connection:
            self.active_connection[chat_id] = []
        self.active_connection[chat_id].append(websocket)

    def disconnect(self, websocket: WebSocket, chat_id: str):
        if chat_id in self.active_connection:
            self.active_connection[chat_id].remove(websocket)
        
        if not self.active_connection[chat_id]:
            del self.active_connection[chat_id]

    async def send_to_all_in_chat(self, message: dict, chat_id: str):
        if chat_id in self.active_connection:
            dead = []
            for connection in self.active_connection[chat_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    dead.append(connection)

            for d in dead:
                self.active_connection[chat_id].remove(d)

    async def send_personal(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)

    async def get_update_parametr(self, websocket: WebSocket):
        pass

manager = ConnectioManager()

@router.websocket("/ws/{chat_id}")
async def websocket_chat(
    chat_id: UUID,
    websocket: WebSocket,
    # current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008, reason="Токен не предоставлен!")
        return
    
    try:
        payload = decode_token(token)

        user_id = UUID(payload.get("sub"))
        user = await db.get(UserModel, user_id)

        if not user or not user.is_active:
            await websocket.close(code=1008, reason="Пользователь по данному токену не найдеен или заблокирован!")
            return 
    
    except Exception:
        await websocket.close(code=1008, reason="Ошибка обработки токена")
        return
    

    chat_id_str = str(chat_id)

    await manager.connect(websocket, chat_id=chat_id_str)

    await manager.send_to_all_in_chat(
        message={"type": "system", "text": f"{user.fio} was join to chat"},
        chat_id=chat_id_str,
    )

    
    try:
        while True:
            data = await websocket.receive_json()

            new_message = MessageModel(
                text=data.get("text"),
                user_id=UUID(str(user.id)),
                chat_id=UUID(str(chat_id)),
                file_url=data.get("file_url"),
                file_name=data.get("file_name"),
                file_size=data.get("file_size"),
                file_type=data.get("file_type"),
            )

            db.add(new_message)

            await db.commit()
            await db.refresh(new_message)


            await manager.send_to_all_in_chat(
                message={
                    "type": "message",
                    "text": new_message.text,
                    "user_id": str(user.id),
                    "fio": user.fio,
                    "created_at": datetime.now(tz=timezone.utc),
                },

                chat_id=chat_id_str,
            )

    except WebSocketDisconnect:
        manager.disconnect(
            websocket,
            chat_id_str,
        )
        
        print("Возникла ошибка соединения! Просьба переподключиться снова!")

        await manager.send_to_all_in_chat(
            message={
                "type": "system",
                "text": f"{user.fio} покинул чат!",
            },

            chat_id=chat_id_str
        )

        


@router.get("/chat_info/{chat_id}", response_model=ChatResponse)
async def read_info_by_chat(
    chat_id: UUID,
    current_user: UserModel = Depends(is_user_admin),
    db: AsyncSession = Depends(get_async_db),
):
    
    stmt = await db.execute(select(ChatModel).where(ChatModel.id == chat_id))

    expired_chat = stmt.scalar_one_or_none()

    if not expired_chat or expired_chat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Чата с ID={chat_id} не существует!",
        )
    
    return ChatResponse(
        id=UUID(str(expired_chat.id)),
        name=expired_chat.name,
        created_at=expired_chat.created_at,
        is_active=expired_chat.is_active
    )


@router.get("/chats_info", response_model=List[ChatResponse])
async def read_info_by_all_chats(
    current_user: UserModel = Depends(is_user_admin),
    db: AsyncSession = Depends(get_async_db),
):
    
    stmt = await db.execute(select(ChatModel).where(ChatModel.is_active == True))

    chats = stmt.scalars().all()

    if chats == [] or chats is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Нет активных существующих чатов!",
        )
    
    return chats

@router.post("/new_chat", response_model=ChatResponse)
async def create_new_chat(
    create_chat: CreateChat = Body(),
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    if current_user.role == UserRole.GUEST:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Данный пользователь не обладает правами для создания чата!"
        )
    

    stmt = await db.execute(select(ChatModel).where(ChatModel.name == create_chat.name))

    expired_chat = stmt.scalar_one_or_none()

    if expired_chat or expired_chat is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Чат с таким названием уже существует!"
        )
    

    new_chat = ChatModel(
        name=create_chat.name,
        is_active=True
    )

    db.add(new_chat)
    await db.commit()
    await db.refresh(new_chat)

    return ChatResponse(
        id=UUID(str(new_chat.id)),
        name=new_chat.name,
        created_at=new_chat.created_at,
        is_active=new_chat.is_active,
    )


@router.patch("/{chat_id}", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def update_chat(
    chat_id: UUID,
    upd_chat: UpdateChat,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    
    if not upd_chat.name or upd_chat.name is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Новое имя чата не задано!",
        )
    
    stmt = await db.execute(select(ChatModel).join(Chat_user_model).where(
        ChatModel.id == chat_id, 
        ChatModel.is_active == True, 
        Chat_user_model.user_id == current_user.id, 
        Chat_user_model.chat_id == chat_id
    )) #добавил, надо потестить

    expired_chat = stmt.scalar_one_or_none()

    if not expired_chat or expired_chat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat with ID={chat_id} is not found!"
        )
    
    expired_chat.name = upd_chat.name

    await db.commit()
    await db.refresh(expired_chat)

    return expired_chat


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat_by_id(
    chat_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = await db.execute(select(ChatModel).join(Chat_user_model).where(
        ChatModel.id == chat_id, 
        ChatModel.is_active == True,
        Chat_user_model.user_id == current_user.id, 
        Chat_user_model.chat_id == chat_id,
    )) #добавил, надо потестить

    expired_chat = stmt.scalar_one_or_none()

    if not expired_chat or expired_chat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat with ID={chat_id} is not found or already delete!",
        )
    

    expired_chat.is_active = False

    await db.commit()
    await db.refresh(expired_chat)