from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import logger

from app.db.models import GroupUser, User, Group


async def link_user_to_group(
    session: AsyncSession,
    user_tg_id: int,
    group_id: int,
) -> None:
    user = await session.scalar(select(User).where(User.telegram_id == user_tg_id))
    group = await session.scalar(select(Group).where(Group.telegram_id == group_id))

    if not user or not group:
        logger.warning(f"Cannot link: user {user_tg_id}, group {group_id}")
        return

    exists = await session.scalar(
        select(GroupUser).where(
            GroupUser.user_id == user.telegram_id,
            GroupUser.group_id == group.telegram_id,
        )
    )

    if exists:
        logger.debug(f"User {user.telegram_id} already linked to group {group.telegram_id}")
        return

    session.add(GroupUser(user_id=user.telegram_id, group_id=group.telegram_id))
    await session.commit()
    logger.info(f"Linked user {user.telegram_id} to group {group.telegram_id}")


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
