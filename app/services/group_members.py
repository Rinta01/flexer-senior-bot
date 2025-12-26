from aiogram.types import User as TgUser, Chat
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import User, Group
from app.config import logger


# Регистрируем группу в БД, если до этого бот ее не знал
async def ensure_group(session: AsyncSession, chat: Chat):
    group = await session.scalar(select(Group).where(Group.telegram_id == chat.id))
    if group:
        logger.debug(f"Group {chat.id} already exists")
        return group

    group = Group(telegram_id=chat.id, title=chat.title)
    session.add(group)
    await session.commit()
    await session.refresh(group)
    logger.info(f"Created new group {chat.title} (id={chat.id})")
    return group


# Регистрируем пользователя в БД, если до этого бот его не знал
async def ensure_user(session: AsyncSession, tg_user: TgUser):
    user = await session.scalar(select(User).where(User.telegram_id == tg_user.id))
    if user:
        logger.debug(f"User {tg_user.id} ({tg_user.full_name}) already exists")
        return user

    user = User(
        telegram_id=tg_user.id,
        username=tg_user.username,
        full_name=f"{tg_user.first_name} {tg_user.last_name or ''}".strip(),
    )
    session.add(user)
    try:
        await session.commit()
        await session.refresh(user)
        logger.info(f"Created new user {user.full_name} (id={user.telegram_id})")
    except Exception as e:
        await session.rollback()
        logger.error(f"Failed to create user {tg_user.id}: {e}", exc_info=True)
        # В случае ошибки пытаемся получить пользователя заново
        user = await session.scalar(select(User).where(User.telegram_id == tg_user.id))
        if not user:
            raise e
    return user
