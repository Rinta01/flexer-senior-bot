import random
from datetime import date, timedelta

from app.config import logger

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession


from app.db.models import (
    User,
    Duty,
    DutyStatus,
    Group,
)
from app.services.group_user_service import get_available_users


async def log_users_and_duties(session: AsyncSession):
    # Debug: вывести всех пользователей
    result = await session.execute(select(User))
    users = result.scalars().all()
    logger.info("=== USERS TABLE ===")
    for u in users:
        logger.info(
            f"id={u.telegram_id}, telegram_id={u.telegram_id}, full_name={u.full_name}, username={u.username}"
        )

    # Debug: вывести все дежурства
    result = await session.execute(select(Duty))
    duties = result.scalars().all()
    logger.info("=== DUTIES TABLE ===")
    for d in duties:
        logger.info(
            f"id={d.id}, user_id={d.user_id}, group_id={d.group_id}, "
            f"week_start={d.week_start}, week_end={d.week_end}, status={d.status}"
        )


async def get_group_pk(session: AsyncSession, group_id: int):
    """Конвертирует telegram_id группы в внутренний PK"""
    group = await session.scalar(select(Group).where(Group.telegram_id == group_id))
    if not group:
        raise ValueError(f"Группа с telegram_id={group_id} не найдена")
    return group.telegram_id


async def get_duty_history(
    session: AsyncSession,
    group_id: int,
    limit: int = 10,
):
    stmt = (
        select(Duty).where(Duty.group_id == group_id).order_by(Duty.week_start.desc()).limit(limit)
    )

    result = await session.execute(stmt)
    duties = result.scalars().all()
    logger.info(f"Fetched duty history for group {group_id}, {len(duties)} records")
    return duties


async def reroll_duty(session: AsyncSession, group_id: int, today: date):
    logger.info(f"Rerolling duty for group {group_id} on {today.isoformat()}")

    # DEBUG
    # await log_users_and_duties(session)

    current = await get_current_duty(session, group_id, today)

    if not current:
        logger.warning(f"No current duty to reroll in group {group_id}")
        raise ValueError("На этой неделе ещё нет дежурного")

    group_pk = await get_group_pk(session, group_id)

    # Получаем всех доступных пользователей
    users = await get_available_users(session, group_pk)

    # Пользователи, которые уже были дежурными
    used_user_ids = {
        row[0]
        for row in (
            await session.execute(
                select(Duty.user_id).where(
                    Duty.group_id == group_pk, Duty.status == DutyStatus.assigned.value
                )
            )
        ).all()
    }

    # Исключаем текущего дежурного
    candidates = [
        u for u in users if u.telegram_id not in used_user_ids or u.telegram_id == current.user_id
    ]
    candidates = [u for u in candidates if u.telegram_id != current.user_id]

    if not candidates:
        logger.info("Reroll impossible: only current user available")
        # возвращаем текущего дежурного без изменений
        return current

    # Есть альтернативные кандидаты — меняем дежурного
    await session.execute(
        update(Duty).where(Duty.id == current.id).values(status=DutyStatus.skipped)
    )

    await session.commit()

    logger.info(f"Marked previous duty {current.id} as skipped")
    # Выбираем нового дежурного, исключая старого
    return await pick_duty(session, group_id, today, exclude_user_ids=[current.user_id])


async def get_current_duty(session: AsyncSession, group_id: int, today: date):
    group_pk = await get_group_pk(session, group_id)
    stmt = (
        select(Duty)
        .where(
            Duty.group_id == group_pk,
            Duty.week_start <= today,
            Duty.week_end >= today,
            Duty.status == DutyStatus.assigned.value,
        )
        .limit(1)
    )
    result = await session.execute(stmt)
    duty = result.scalar_one_or_none()
    logger.debug(f"get_current_duty for group {group_id} on {today}: {duty}")
    return duty


async def pick_duty(
    session: AsyncSession, group_id: int, today: date, exclude_user_ids: list[int] | None = None
):
    logger.info(f"Picking duty for group {group_id} on {today.isoformat()}")

    group_pk = await get_group_pk(session, group_id)

    existing = await get_current_duty(session, group_id, today)
    if existing and (not exclude_user_ids or existing.user_id not in exclude_user_ids):
        logger.info(f"Duty already assigned: {existing.user_id} in group {group_id}")
        return existing

    users = await get_available_users(session, group_pk)
    if not users:
        logger.warning(f"No available users for group {group_id}")
        raise ValueError("Нет доступных участников для выбора")

    used_user_ids = {
        row[0]
        for row in (
            await session.execute(
                select(Duty.user_id).where(
                    Duty.group_id == group_pk, Duty.status == DutyStatus.assigned.value
                )
            )
        ).all()
    }

    if exclude_user_ids:
        used_user_ids.update(exclude_user_ids)

    candidates = [user for user in users if user.telegram_id not in used_user_ids]
    # Если все уже были — начинаем новый круг
    if not candidates:
        candidates = users  # начинаем новый круг

    selected = random.choice(candidates)

    # Неделя: понедельник - воскресенье
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    duty = Duty(
        group_id=group_pk,
        user_id=selected.telegram_id,
        week_start=week_start,
        week_end=week_end,
        status=DutyStatus.assigned,
    )
    session.add(duty)
    await session.commit()
    await session.refresh(duty)

    logger.info(
        f"Selected user {selected.full_name} (id={selected.telegram_id}) for duty in group {group_id}"
    )

    # DEBUG
    # await log_users_and_duties(session)

    return duty
