from apscheduler.schedulers.background import BackgroundScheduler

from apps.api.config import get_settings
from apps.worker.jobs.creator_jobs import collect_creator_watch_targets
from apps.worker.jobs.metrics_jobs import collect_due_post_metrics
from apps.worker.jobs.trending_collector import collect_trending


def create_scheduler() -> BackgroundScheduler:
    settings = get_settings()
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    scheduler.add_job(
        collect_due_post_metrics,
        "interval",
        minutes=settings.metrics_collection_interval_minutes,
        id="collect_due_post_metrics",
        replace_existing=True,
    )
    scheduler.add_job(
        collect_creator_watch_targets,
        "interval",
        minutes=settings.creator_watch_interval_minutes,
        id="collect_creator_watch_targets",
        replace_existing=True,
    )
    scheduler.add_job(
        collect_trending,
        "interval",
        minutes=settings.trending_collection_interval_minutes,
        id="collect_trending",
        replace_existing=True,
    )
    return scheduler
