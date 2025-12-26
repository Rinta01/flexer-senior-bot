from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from datetime import date

from sqlalchemy import select

from app.db.deps import get_session
from app.db.models import GroupUser, User, DutyStatus

from app.config import logger

from app.services.duty_service import pick_duty, get_current_duty, get_duty_history, reroll_duty
from app.services.group_members import ensure_group, ensure_user
from app.services.group_user_service import link_user_to_group, unlink_user_from_group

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

        # Гарантируем, что инициатор участвует в пуле
        await link_user_to_group(session, message.from_user.id, message.chat.id)

        try:
            duty = await reroll_duty(
                session=session,
                group_id=message.chat.id,
                today=date.today(),
            )
        except ValueError as e:
            await message.answer(str(e))
            return

        logger.info(f"Reroll result in group {message.chat.id}: {duty.user_id}")

        # Если выбрать больше некого
        if duty.user_id == message.from_user.id:
            await message.answer(
                "⚠️ Переизбрать дежурного невозможно — остался только текущий пользователь."
            )
            logger.info(f"Reroll impossible in group {message.chat.id}, only one participant")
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
        await message.answer("🔄 Переизбрание завершено!\n\n" f"🎉 Новый дежурный:\n{mention}")
        logger.info(f"Reroll successful in group {message.chat.id}, new duty {user.telegram_id}")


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

        # Гарантируем, что пользователь участвует в пуле
        await link_user_to_group(session, user.telegram_id, message.chat.id)

        try:
            duty = await pick_duty(
                session=session,
                group_id=message.chat.id,
                today=date.today(),
            )
        except ValueError:
            logger.warning(f"/force_pick failed in group {message.chat.id}: no available users")
            await message.answer(
                "Нет доступных участников для выбора. " "Попросите участников использовать /join."
            )
            return

        picked_user = await session.get(User, duty.user_id)

        if not picked_user:
            await message.answer("Пользователь куда-то пропал...")
            return

        mention = (
            f"@{picked_user.username}"
            if picked_user.username
            else f"<a href='tg://user?id={picked_user.telegram_id}'>{picked_user.full_name}</a>"
        )

        await message.answer("🎉 Дежурный на неделю:\n" f"{mention}")
        logger.info(
            f"/force_pick successful in group {message.chat.id}, picked user {picked_user.telegram_id}"
        )


@router.message(Command("join"))
async def join(message: Message):
    """Позволяет пользователю зарегистрироваться в пуле участников дежурств"""
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Эта команда работает только в группе.")
        return

    if not message.from_user:
        await message.answer("Пользователь куда-то пропал...")
        return

    async for session in get_session():
        await ensure_group(session, message.chat)
        user = await ensure_user(session, message.from_user)

        added = await link_user_to_group(
            session=session,
            user_id=user.telegram_id,
            group_id=message.chat.id,
        )

        if not added:
            await message.answer("ℹ️ Ты уже участвуешь в выборе дежурного.")
            logger.info(f"User {user.telegram_id} already in group {message.chat.id}")
            return

        await message.answer(f"✅ {user.full_name} добавлен в список участников дежурств!")
        logger.info(f"User {user.telegram_id} joined group {message.chat.id}")


@router.message(Command("leave"))
async def leave(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Команда работает только в группе.")
        return

    if not message.from_user:
        await message.answer("Пользователь куда-то пропал...")
        return

    async for session in get_session():
        await ensure_group(session, message.chat)
        user = await ensure_user(session, message.from_user)

        removed = await unlink_user_from_group(
            session=session,
            user_id=user.telegram_id,
            group_id=message.chat.id,
        )

        if not removed:
            await message.answer("ℹ️ Ты и так не участвуешь в выборе дежурного.")
            return

        await message.answer(f"❌ {user.full_name} удалён из списка участников.")
        logger.info(f"User {user.telegram_id} left group {message.chat.id}")


@router.message(Command("participants"))
async def participants(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Команда работает только в группе.")
        return

    async for session in get_session():
        await ensure_group(session, message.chat)

        result = await session.execute(
            select(User)
            .join(GroupUser, GroupUser.user_id == User.telegram_id)
            .where(GroupUser.group_id == message.chat.id)
            .order_by(User.full_name)
        )

        users = result.scalars().all()

        if not users:
            await message.answer("В пуле дежурств пока нет участников.")
            return

        lines = ["👥 Участники дежурств:\n"]

        for user in users:
            mention = (
                f"@{user.username}"
                if user.username
                else f"<a href='tg://user?id={user.telegram_id}'>{user.full_name}</a>"
            )
            lines.append(f"• {mention}")

        await message.answer("\n".join(lines))
        logger.info(f"/participants requested in group {message.chat.id}, count={len(users)}")
