from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import User, Group


async def ensure_group(session: AsyncSession, message: Message) -> Group:
    group = await session.get(Group, message.chat.id)
    if not group:
        group = Group(
            telegram_id=message.chat.id,
            title=message.chat.title or "Unknown",
        )
        session.add(group)
    return group


async def ensure_user(session: AsyncSession, message: Message) -> User:
    tg_user = message.from_user
    user = await session.get(User, tg_user.id)

    if not user:
        user = User(
            telegram_id=tg_user.id,
            username=tg_user.username,
            full_name=tg_user.full_name,
        )
        session.add(user)

    return user
