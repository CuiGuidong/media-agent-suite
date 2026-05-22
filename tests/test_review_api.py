import asyncio
from collections.abc import Generator
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings
from packages.agents.review_agent import ReviewAgent
from packages.core.reviews.service import ReviewService
from packages.storage import database, models


@pytest.fixture
def db_session() -> Generator[Session]:
    get_settings.cache_clear()
    database._engine = None
    connection = database.get_engine().connect()
    transaction = connection.begin()
    session_factory = sessionmaker(
        bind=connection, autoflush=False, autocommit=False, future=True
    )
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


def _ensure_account(session: Session, platform_code: str = "xiaohongshu") -> models.Account:
    platform = session.scalar(
        select(models.Platform).where(models.Platform.code == platform_code)
    )
    if platform is None:
        platform = models.Platform(code=platform_code, name=platform_code)
        session.add(platform)
        session.flush()
    account = models.Account(platform_id=platform.id, display_name="测试账号")
    session.add(account)
    session.flush()
    return account


def _create_post_with_snapshots(
    session: Session, snapshot_count: int = 3
) -> models.PublishedPost:
    account = _ensure_account(session)
    post = models.PublishedPost(
        platform_code="xiaohongshu",
        account_id=account.id,
        post_url="https://example.com/post/1",
        title="测试作品",
        status="active",
    )
    session.add(post)
    session.flush()

    for i in range(snapshot_count):
        snapshot = models.MetricSnapshot(
            published_post_id=post.id,
            collected_at=datetime(2026, 5, 20, 10, 0, 0) + timedelta(hours=i * 6),
            views=100 * (i + 1),
            likes=10 * (i + 1),
            comments=2 * (i + 1),
            shares=i,
            favorites=5 * (i + 1),
        )
        session.add(snapshot)
    session.flush()
    return post


LLM_SUCCESS_RESPONSE = (
    '{"trend": "rising", "trend_detail": "浏览量持续增长", "anomalies": [], '
    '"summary": "表现优秀", "suggested_action": "追投"}'
)


def test_review_post_normal(db_session: Session):
    post = _create_post_with_snapshots(db_session, snapshot_count=3)
    agent = ReviewAgent(base_url="http://fake", api_key="fake", model="fake")
    agent.analyze = AsyncMock(return_value=LLM_SUCCESS_RESPONSE)

    service = ReviewService(session=db_session, agent=agent)
    result = asyncio.run(service.review_post(post.id))

    assert result is not None
    assert result.post_id == post.id
    assert result.platform_code == "xiaohongshu"
    assert result.snapshots_used == 3
    assert result.analysis["trend"] == "rising"
    assert result.analysis["suggested_action"] == "追投"


def test_review_post_not_found(db_session: Session):
    agent = ReviewAgent(base_url="http://fake", api_key="fake", model="fake")
    service = ReviewService(session=db_session, agent=agent)
    result = asyncio.run(service.review_post(99999))
    assert result is None


def test_review_post_no_snapshots(db_session: Session):
    account = _ensure_account(db_session, "weibo")
    post = models.PublishedPost(
        platform_code="weibo",
        account_id=account.id,
        post_url="https://example.com/2",
        title="无快照作品",
        status="active",
    )
    db_session.add(post)
    db_session.flush()

    agent = ReviewAgent(base_url="http://fake", api_key="fake", model="fake")
    agent.analyze = AsyncMock()

    service = ReviewService(session=db_session, agent=agent)
    result = asyncio.run(service.review_post(post.id))

    assert result is not None
    assert result.snapshots_used == 0
    assert result.analysis["trend"] == "insufficient_data"
    agent.analyze.assert_not_called()


def test_review_post_insufficient_snapshots(db_session: Session):
    post = _create_post_with_snapshots(db_session, snapshot_count=1)
    agent = ReviewAgent(base_url="http://fake", api_key="fake", model="fake")
    agent.analyze = AsyncMock()

    service = ReviewService(session=db_session, agent=agent)
    result = asyncio.run(service.review_post(post.id))

    assert result is not None
    assert result.snapshots_used == 1
    assert result.analysis["trend"] == "insufficient_data"
    agent.analyze.assert_not_called()


def test_review_post_llm_failure(db_session: Session):
    post = _create_post_with_snapshots(db_session, snapshot_count=3)
    agent = ReviewAgent(base_url="http://fake", api_key="fake", model="fake")
    fallback_json = (
        '{"trend": "insufficient_data", "trend_detail": "", "anomalies": [], '
        '"summary": "", "suggested_action": ""}'
    )
    agent.analyze = AsyncMock(return_value=fallback_json)

    service = ReviewService(session=db_session, agent=agent)
    result = asyncio.run(service.review_post(post.id))

    assert result is not None
    assert result.analysis["trend"] == "insufficient_data"


def test_review_post_llm_non_json(db_session: Session):
    post = _create_post_with_snapshots(db_session, snapshot_count=3)
    agent = ReviewAgent(base_url="http://fake", api_key="fake", model="fake")
    agent.analyze = AsyncMock(return_value="这不是 JSON 响应")

    service = ReviewService(session=db_session, agent=agent)
    result = asyncio.run(service.review_post(post.id))

    assert result is not None
    assert result.analysis["trend"] == "insufficient_data"
    assert "这不是 JSON 响应" in result.analysis["summary"]
