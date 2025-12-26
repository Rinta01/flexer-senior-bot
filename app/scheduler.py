from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from app.config import settings


def setup_scheduler(job):
    scheduler = AsyncIOScheduler(timezone=settings.timezone)

    scheduler.add_job(
        job,
        CronTrigger(day_of_week="sun", hour=15, minute=0),
        id="weekly_duty",
        replace_existing=True,
    )

    scheduler.start()
