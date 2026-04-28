from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from typing import AsyncGenerator

from app.config import settings

engine = create_async_engine(
    settings.get_db_url,
    echo=True,
    pool_pre_ping=True,
)

async_sesion = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    class_=AsyncSession,
    autoflush=False,
    autocommit=False,
)

async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_sesion() as session:
        try:
            yield session
        finally:
            await session.close()