from datetime import date
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Duty, DutyStatus, User
from app.services.duty_selector import DutySelector


async def get_current_duty(
    session,
    group_id: int,
    today: date,
) -> Duty | None:
    stmt = (
        select(Duty)
        .where(
            Duty.group_id == group_id,
            Duty.week_start <= today,
            Duty.week_end >= today,
            Duty.status == DutyStatus.assigned,
        )
        .limit(1)
    )

    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def pick_duty(
    session: AsyncSession,
    group_id: int,
    today: date,
) -> Duty:
    existing = await get_current_duty(session, group_id, today)
    if existing:
        return existing

    # все пользователи, которые уже были дежурными в этом цикле
    used_users = {
        row[0]
        for row in (
            await session.execute(
                select(Duty.user_id).where(
                    Duty.group_id == group_id,
                    Duty.status == DutyStatus.assigned,
                )
            )
        ).all()
    }

    users = (await session.execute(select(User.telegram_id))).scalars().all()

    available = [u for u in users if u not in used_users]

    if not available:
        raise RuntimeError("No available users")

    selected_user = DutySelector.select_user(available)
    week_start, week_end = DutySelector.week_bounds(today)

    duty = Duty(
        user_id=selected_user,
        group_id=group_id,
        week_start=week_start,
        week_end=week_end,
        status=DutyStatus.assigned,
    )

    session.add(duty)
    await session.commit()
    return duty
