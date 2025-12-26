from aiogram import Router, F
from aiogram.types import Message

from app.db.deps import get_session
from app.services.group_user_service import link_user_to_group
from app.services.group_members import ensure_user, ensure_group
from app.config import logger

router = Router()


@router.message(F.chat.type.in_(["group", "supergroup"]))
async def track_group_activity(message: Message) -> None:
    if not message.from_user:
        return

    async for session in get_session():
        await ensure_group(session, message.chat)
        user = await ensure_user(session, message.from_user)
        added = await link_user_to_group(
            session=session,
            user_id=message.from_user.id,
            group_id=message.chat.id,
        )

        added = await link_user_to_group(session, user.telegram_id, message.chat.id)
        if added:
            logger.info(f"User {user.telegram_id} joined group {message.chat.id}")
        else:
            logger.info(f"User {user.telegram_id} already in group {message.chat.id}")
