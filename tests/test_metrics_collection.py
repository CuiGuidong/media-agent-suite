import asyncio
from collections.abc import Generator

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings
from apps.worker.jobs import metrics_jobs
from packages.core.entities import PublishedPostCreate
from packages.core.metrics.service import MetricsService
from packages.storage import database, models


class FakeMetricsBridge:
    def __init__(self) -> None:
        self.calls: list[dict[str, str]] = []

    async def read_post_metrics(self, platform: str, post_url: str) -> dict:
        self.calls.append({"platform": platform, "post_url": post_url})
        return {
            "ok": True,
            "content": {
                "metrics": {
                    "views": 100 + len(self.calls),
                    "likes": 10 + len(self.calls),
                    "comments": 2,
                    "shares": None,
                    "favorites": 5,
                }
            },
        }


@pytest.fixture
def db_session() -> Generator[Session]:
    get_settings.cache_clear()
    database._engine = None
    connection = database.get_engine().connect()
    transaction = connection.begin()
    session_factory = sessionmaker(bind=connection, autoflush=False, autocommit=False, future=True)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


def create_account(session: Session) -> models.Account:
    platform = session.scalar(select(models.Platform).where(models.Platform.code == "xiaohongshu"))
    if platform is None:
        platform = models.Platform(code="xiaohongshu", name="小红书")
        session.add(platform)
        session.flush()
    account = models.Account(platform_id=platform.id, display_name="指标账号")
    session.add(account)
    session.flush()
    return account


def test_collect_post_metrics_appends_snapshots(db_session: Session) -> None:
    bridge = FakeMetricsBridge()
    service = MetricsService(db_session, bridge)
    account = create_account(db_session)
    post = service.create_published_post(
        PublishedPostCreate(
            platform_code="xiaohongshu",
            account_id=account.id,
            post_url="https://www.xiaohongshu.com/explore/test",
            title="测试笔记",
        )
    )

    first = asyncio.run(service.collect_post_metrics(post.id))
    second = asyncio.run(service.collect_post_metrics(post.id))

    assert first is not None
    assert second is not None
    assert first.id != second.id
    snapshots = service.list_snapshots(post.id)
    assert len(snapshots) == 2
    assert [snapshot.likes for snapshot in snapshots] == [11, 12]


def test_worker_can_trigger_metric_collection(monkeypatch: pytest.MonkeyPatch, db_session: Session) -> None:
    bridge = FakeMetricsBridge()
    service = MetricsService(db_session, bridge)
    account = create_account(db_session)
    service.create_published_post(
        PublishedPostCreate(
            platform_code="xiaohongshu",
            account_id=account.id,
            post_url="https://www.xiaohongshu.com/explore/worker",
            title="Worker 笔记",
        )
    )
    monkeypatch.setattr(metrics_jobs, "get_session", lambda: db_session)
    monkeypatch.setattr(metrics_jobs, "get_browser_bridge_client", lambda: bridge)

    collected = metrics_jobs.collect_due_post_metrics()

    assert collected >= 1
    assert {
        "platform": "xiaohongshu",
        "post_url": "https://www.xiaohongshu.com/explore/worker",
    } in bridge.calls
