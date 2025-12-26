from collections.abc import AsyncIterator
from app.db.session import AsyncSessionLocal


async def get_session() -> AsyncIterator:
    async with AsyncSessionLocal() as session:
        yield session
