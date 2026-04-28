from re import A
from app.routers import users, chats, admin, messages


from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles


app = FastAPI(
    title="VebPractic best site of DevOps community",
    version="0.1.0"
)

app.include_router(users.router) #подключение ручек пользователей
app.include_router(chats.router) #подключение ручек чата
app.include_router(admin.router) #подключение ручек админки
app.include_router(messages.router) #подключение ручек сообщений



app.mount("/static", StaticFiles(directory="/app/static"), name="static")

@app.get("/api")
async def hello():
    return {
        "message": "Start had been success! Hello, World!"
    }