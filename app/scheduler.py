from typing import Callable, Awaitable
from apscheduler.schedulers.asyncio import (  # pyright: ignore[reportMissingTypeStubs]
    AsyncIOScheduler,
)
from apscheduler.triggers.cron import CronTrigger  # pyright: ignore[reportMissingTypeStubs]
from app.config import settings

# Тип для асинхронной задачи: функция, которая возвращает Awaitable[None]
AsyncJobType = Callable[..., Awaitable[None]]


def setup_scheduler(job: AsyncJobType) -> None:
    scheduler: AsyncIOScheduler = AsyncIOScheduler(timezone=settings.timezone)

    scheduler.add_job(  # pyright: ignore[reportUnknownMemberType]
        job,
        CronTrigger(day_of_week="sun", hour=15, minute=0),
        id="weekly_duty",
        replace_existing=True,
    )

    scheduler.start()
