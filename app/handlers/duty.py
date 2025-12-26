from datetime import date

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.db.deps import get_session
from app.services.duty_service import pick_duty
from app.services.group_members import ensure_group, ensure_user

router = Router()


@router.message(Command("force_pick"))
async def force_pick(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Эта команда работает только в группе.")
        return

    async for session in get_session():
        await ensure_group(session, message)
        await ensure_user(session, message)

        duty = await pick_duty(
            session=session,
            group_id=message.chat.id,
            today=date.today(),
        )

        user = message.from_user

        mention = (
            f"@{user.username}"
            if user.username
            else f"<a href='tg://user?id={user.id}'>{user.full_name}</a>"
        )

        await message.answer(
            f"🗓 Неделя: {duty.week_start} – {duty.week_end}\n\n" f"🎉 Дежурный выбран:\n{mention}"
        )
