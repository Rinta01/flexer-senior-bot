from aiogram import Router, F
from aiogram.types import Message

from app.db.deps import get_session
from app.services.group_user_service import link_user_to_group
from app.services.group_members import ensure_user, ensure_group
from app.config import logger

router = Router()


# Отслеживание активности участников
@router.message(F.chat.type.in_(["group", "supergroup"]))
async def track_group_activity(message: Message) -> None:
    if not message.from_user:
        return

    async for session in get_session():
        await ensure_group(session, message.chat)
        user = await ensure_user(session, message.from_user)
        await link_user_to_group(
            session=session,
            user_tg_id=message.from_user.id,
            group_id=message.chat.id,
        )
        logger.info(
            f"Tracked message from user {user.full_name} (id={user.telegram_id}) "
            f"in group {message.chat.title} (id={message.chat.id})"
        )
