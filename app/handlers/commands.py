from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select

from datetime import date

from app.db.deps import get_session
from app.db.models import User, DutyStatus

from app.config import logger

from app.services.duty_service import pick_duty, get_current_duty, get_duty_history, reroll_duty
from app.services.group_members import ensure_group, ensure_user
from app.services.group_user_service import link_user_to_group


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

        if not user:
            await message.answer("Пользователь куда-то пропал...")
            return

        mention = (
            f"@{user.username}"
            if user.username
            else f"<a href='tg://user?id={user.telegram_id}'>{user.full_name}</a>"
        )

        await message.answer(
            f"🗓 Текущая неделя: {duty.week_start} – {duty.week_end}\n\n" f"🎉 Дежурный:\n{mention}"
        )


@router.message(Command("reroll"))
async def reroll(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Команда работает только в группе.")
        return

    if not message.from_user:
        await message.answer("Пользователь куда-то пропал...")
        return

    async for session in get_session():
        await ensure_user(session, message.from_user)
        await ensure_group(session, message.chat)
        await link_user_to_group(session, message.from_user.id, message.chat.id)

        try:
            duty = await reroll_duty(session, message.chat.id, today=date.today())
        except ValueError as e:
            await message.answer(str(e))
            return

        logger.info(f"{duty.user_id}, {message.from_user.id:}")

        # Если reroll вернул того же пользователя — сообщение о невозможности переизбрания
        if duty.user_id == message.from_user.id:
            await message.answer(
                "⚠️ Переизбрать дежурного невозможно — остался только текущий пользователь."
            )
            logger.info(
                f"Reroll impossible in group {message.chat.id}, only current user available"
            )
            return

        # Иначе — обычное сообщение с новым дежурным
        result = await session.execute(select(User).where(User.telegram_id == duty.user_id))
        user = result.scalar_one()

        mention = (
            f"@{user.username}"
            if user.username
            else f"<a href='tg://user?id={user.telegram_id}'>{user.full_name}</a>"
        )
        await message.answer("🔄 Переизбрание завершено!\n\n" f"🎉 Новый дежурный:\n{mention}")
        logger.info(f"Reroll successful in group {message.chat.id}, new duty: {user.telegram_id}")


@router.message(Command("history"))
async def history(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Команда работает только в группе.")
        return

    async for session in get_session():
        duties = await get_duty_history(
            session=session,
            group_id=message.chat.id,
        )

        if not duties:
            await message.answer("История дежурств пуста.")
            return

        lines = ["📜 История дежурств:\n"]

        for duty in duties:
            user = await session.get(User, duty.user_id)
            status = "✅" if duty.status == DutyStatus.assigned else "⏭"

            if not user:
                await message.answer("Пользователь куда-то пропал...")
                return

            name = user.username or user.full_name

            lines.append(f"{status} {duty.week_start} – {duty.week_end}: {name}")

        await message.answer("\n".join(lines))


@router.message(Command("force_pick"))
async def force_pick(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Команда работает только в группе.")
        return

    if not message.from_user:
        await message.answer("Пользователь куда-то пропал...")
        return

    async for session in get_session():
        # Гарантируем, что группа и пользователь существуют
        await ensure_group(session, message.chat)
        user = await ensure_user(session, message.from_user)

        # Гарантируем связь пользователя с группой
        await link_user_to_group(session, user.telegram_id, message.chat.id)

        # Выбираем дежурного
        try:
            duty = await pick_duty(session=session, group_id=message.chat.id, today=date.today())
            logger.info(f"/force_pick: picked {duty.user_id} in group {message.chat.id}")
        except ValueError:
            logger.warning(f"/force_pick failed: {ValueError}")
            await message.answer(
                "Нет доступных участников для выбора. Попросите участников написать любое сообщение или использовать /join."
            )
            return

        # Формируем упоминание
        mention = (
            f"@{user.username}"
            if user.username
            else f"<a href='tg://user?id={user.telegram_id}'>{user.full_name}</a>"
        )

        await message.answer("🎉 Дежурный на неделю:\n" f"{mention}")
