import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import settings
from app.handlers import commands
from app.db.init_db import init_db

from app.scheduler import setup_scheduler
from app.jobs.weekly_duty import weekly_duty_job
from app.handlers.common import router as common_router


async def main() -> None:
    await init_db()

    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    print("Starting Flexer Senior bot...")

    dp.include_router(commands.router)
    dp.include_router(common_router)

    setup_scheduler(
        lambda: weekly_duty_job(
            bot=bot,
            group_id=ВАШ_GROUP_ID,
        )
    )

    await dp.start_polling(bot)  # type: ignore


if __name__ == "__main__":
    asyncio.run(main())
