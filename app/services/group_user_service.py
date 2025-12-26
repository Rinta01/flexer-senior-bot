from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import logger

from app.db.models import GroupUser, User

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def link_user_to_group(
    session: AsyncSession,
    user_id: int,
    group_id: int,
) -> bool:
    """
    Добавляет пользователя в группу (пул дежурств).
    Идемпотентно: если пользователь уже есть, не добавляет.
    Возвращает True, если пользователь был добавлен, False если уже существовал.
    """
    result = await session.execute(
        select(GroupUser).where(
            GroupUser.user_id == user_id,
            GroupUser.group_id == group_id,
        )
    )
    link = result.scalar_one_or_none()
    if link:
        return False  # Уже есть

    new_link = GroupUser(user_id=user_id, group_id=group_id)
    session.add(new_link)
    await session.commit()
    return True


async def unlink_user_from_group(
    session: AsyncSession,
    user_id: int,
    group_id: int,
) -> bool:
    """
    Удаляет пользователя из группы (пула дежурств).
    Идемпотентно: если пользователя нет, ничего не делает.
    Возвращает True, если запись была удалена, False если её не было.
    """
    result = await session.execute(
        select(GroupUser).where(
            GroupUser.user_id == user_id,
            GroupUser.group_id == group_id,
        )
    )
    link = result.scalar_one_or_none()
    if not link:
        return False  # Пользователя нет

    await session.execute(
        delete(GroupUser).where(
            GroupUser.user_id == user_id,
            GroupUser.group_id == group_id,
        )
    )
    await session.commit()
    return True


async def get_available_users(
    session: AsyncSession,
    group_id: int,
) -> list[User]:
    stmt = (
        select(User)
        .join(GroupUser, GroupUser.user_id == User.telegram_id)
        .where(GroupUser.group_id == group_id)
    )

    result = await session.execute(stmt)
    users = list(result.scalars())
    logger.debug(f"Available users for group {group_id}: {[u.telegram_id for u in users]}")
    return users
