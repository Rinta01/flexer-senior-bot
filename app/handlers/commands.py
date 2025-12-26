from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from datetime import date

from app.db.deps import get_session
from app.services.duty_service import get_current_duty
from app.db.models import User

router = Router()


@router.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "Я — <b>Флексер старший</b>.\n" "Раз в неделю я выбираю дежурного для мероприятий."
    )


@router.message(Command("who"))
async def who(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Команда работает только в группе.")
        return

    async for session in get_session():
        duty = await get_current_duty(
            session=session,
            group_id=message.chat.id,
            today=date.today(),
        )

        if not duty:
            await message.answer("На этой неделе дежурный не назначен.")
            return

        user = await session.get(User, duty.user_id)

        mention = (
            f"@{user.username}"
            if user.username
            else f"<a href='tg://user?id={user.telegram_id}'>{user.full_name}</a>"
        )

        await message.answer(
            f"🗓 Текущая неделя: {duty.week_start} – {duty.week_end}\n\n" f"🎉 Дежурный:\n{mention}"
        )
