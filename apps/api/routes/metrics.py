from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from apps.api.dependencies import get_browser_bridge_client, get_db_session
from packages.core.entities import MetricSnapshotRead
from packages.core.metrics.service import MetricsService
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage import models

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]
BridgeClient = Annotated[BrowserBridgeClient, Depends(get_browser_bridge_client)]


@router.get("/overview")
async def metrics_overview(session: DbSession) -> dict:
    topic_count = session.scalar(select(func.count(models.Topic.id))) or 0
    approved_topics = session.scalar(select(func.count(models.Topic.id)).where(models.Topic.status == "approved")) or 0
    variant_count = session.scalar(select(func.count(models.ContentVariant.id))) or 0
    publish_task_count = session.scalar(select(func.count(models.PublishTask.id))) or 0
    waiting_tasks = (
        session.scalar(
            select(func.count(models.PublishTask.id)).where(models.PublishTask.status == "waiting_human_confirm")
        )
        or 0
    )
    post_count = session.scalar(select(func.count(models.PublishedPost.id))) or 0
    creator_count = session.scalar(select(func.count(models.CreatorWatch.id))) or 0

    snapshots = session.scalars(
        select(models.MetricSnapshot).order_by(models.MetricSnapshot.collected_at.desc()).limit(200)
    ).all()
    trend_by_day: dict[str, dict[str, int]] = {}
    for snapshot in reversed(snapshots):
        day = snapshot.collected_at.strftime("%m-%d")
        item = trend_by_day.setdefault(day, {"day": day, "views": 0, "followers": 0})
        item["views"] += snapshot.views or 0
        item["followers"] += snapshot.followers or 0

    platform_summary: dict[str, dict[str, int]] = {}
    for variant in session.scalars(select(models.ContentVariant)).all():
        item = platform_summary.setdefault(variant.platform_code, {"total": 0, "approved": 0})
        item["total"] += 1
        if variant.status == "approved":
            item["approved"] += 1

    recent_topics = session.scalars(select(models.Topic).order_by(models.Topic.id.desc()).limit(6)).all()
    queue = session.scalars(select(models.PublishTask).order_by(models.PublishTask.id.desc()).limit(6)).all()
    creator_posts_count = session.scalar(select(func.count(models.CreatorPost.id))) or 0

    return {
        "cards": {
            "topics": topic_count,
            "approvedTopics": approved_topics,
            "variants": variant_count,
            "publishTasks": publish_task_count,
            "waitingHumanConfirm": waiting_tasks,
            "posts": post_count,
            "creators": creator_count,
            "creatorPosts": creator_posts_count,
        },
        "trend": list(trend_by_day.values()),
        "platformVariants": [
            {
                "platform": platform,
                "draft": summary["total"] - summary["approved"],
                "ready": summary["approved"],
            }
            for platform, summary in platform_summary.items()
        ],
        "topics": [
            {"status": topic.status, "title": topic.title, "platform": "全平台"} for topic in recent_topics
        ],
        "queue": [
            {
                "platform": task.platform_code,
                "kind": "发布任务",
                "status": task.status,
                "time": task.scheduled_at.strftime("%H:%M") if task.scheduled_at else "待定",
            }
            for task in queue
        ],
        "creatorRadar": [
            {"subject": "博主", "value": min(int(creator_count) * 10, 100)},
            {"subject": "作品", "value": min(int(creator_posts_count) * 10, 100)},
            {"subject": "选题", "value": min(int(topic_count) * 5, 100)},
            {"subject": "发布", "value": min(int(publish_task_count) * 10, 100)},
            {"subject": "快照", "value": min(len(snapshots) * 5, 100)},
        ],
    }


@router.get("/posts/{post_id}", response_model=list[MetricSnapshotRead])
async def list_post_metrics(post_id: int, session: DbSession, bridge: BridgeClient) -> list[MetricSnapshotRead]:
    return MetricsService(session, bridge).list_snapshots(post_id)


@router.post("/posts/{post_id}/collect", response_model=MetricSnapshotRead)
async def collect_post_metrics(post_id: int, session: DbSession, bridge: BridgeClient) -> MetricSnapshotRead:
    snapshot = await MetricsService(session, bridge).collect_post_metrics(post_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="published post not found")
    session.commit()
    return snapshot
