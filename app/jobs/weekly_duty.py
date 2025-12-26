from datetime import date
from aiogram import Bot

from app.db.deps import get_session
from app.services.duty_service import pick_duty
from app.db.models import User


async def weekly_duty_job(bot: Bot, group_id: int):
    async for session in get_session():
        duty = await pick_duty(
            session=session,
            group_id=group_id,
            today=date.today(),
        )

        user = await session.get(User, duty.user_id)

        mention = (
            f"@{user.username}"
            if user.username
            else f"<a href='tg://user?id={user.telegram_id}'>{user.full_name}</a>"
        )

        await bot.send_message(
            chat_id=group_id,
            text=(
                f"🗓 Неделя: {duty.week_start} – {duty.week_end}\n\n"
                f"🎉 Дежурный недели:\n{mention}\n\n"
                f"Ждём анонс мероприятия!"
            ),
        )
