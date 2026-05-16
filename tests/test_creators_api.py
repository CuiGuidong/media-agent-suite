from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings
from apps.api.dependencies import get_browser_bridge_client, get_db_session
from apps.api.main import create_app
from apps.worker.jobs import creator_jobs
from packages.storage import database


class FakeCreatorBridge:
    def __init__(self) -> None:
        self.calls: list[dict[str, str]] = []

    async def read_profile_metrics(self, platform: str, profile_url: str) -> dict:
        self.calls.append({"platform": platform, "profile_url": profile_url})
        return {
            "ok": True,
            "content": {
                "metrics": {"followers": 1000, "likes": 2000, "postsCount": 3},
                "recentPosts": [
                    {
                        "url": "https://www.xiaohongshu.com/explore/a",
                        "title": "爆款标题",
                        "bodyExcerpt": "评论区问题",
                        "metrics": {"likes": 88},
                    }
                ],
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


@pytest.fixture
def client(db_session: Session) -> Generator[tuple[TestClient, FakeCreatorBridge]]:
    app = create_app()
    bridge = FakeCreatorBridge()

    def override_session() -> Generator[Session]:
        yield db_session

    def override_bridge() -> FakeCreatorBridge:
        return bridge

    app.dependency_overrides[get_db_session] = override_session
    app.dependency_overrides[get_browser_bridge_client] = override_bridge
    with TestClient(app) as test_client:
        yield test_client, bridge


def test_create_and_collect_creator_watch(client: tuple[TestClient, FakeCreatorBridge]) -> None:
    test_client, bridge = client
    created = test_client.post(
        "/api/creators",
        json={
            "platform_code": "xiaohongshu",
            "nickname": "对标博主",
            "profile_url": "https://www.xiaohongshu.com/user/profile/abc",
            "tags": ["育儿"],
        },
    )
    assert created.status_code == 200
    watch = created.json()

    collected = test_client.post(f"/api/creators/{watch['id']}/collect")

    assert collected.status_code == 200
    posts = collected.json()
    assert posts[0]["title"] == "爆款标题"
    assert posts[0]["metrics"]["likes"] == 88
    assert bridge.calls == [
        {
            "platform": "xiaohongshu",
            "profile_url": "https://www.xiaohongshu.com/user/profile/abc",
        }
    ]

    listed_posts = test_client.get(f"/api/creators/{watch['id']}/posts")
    assert listed_posts.status_code == 200
    assert len(listed_posts.json()) == 1


def test_worker_can_collect_creator_watch_targets(
    monkeypatch: pytest.MonkeyPatch,
    client: tuple[TestClient, FakeCreatorBridge],
    db_session: Session,
) -> None:
    test_client, bridge = client
    test_client.post(
        "/api/creators",
        json={
            "platform_code": "xiaohongshu",
            "nickname": "Worker 对标",
            "profile_url": "https://www.xiaohongshu.com/user/profile/worker",
        },
    )
    monkeypatch.setattr(creator_jobs, "get_session", lambda: db_session)
    monkeypatch.setattr(creator_jobs, "get_browser_bridge_client", lambda: bridge)

    collected = creator_jobs.collect_creator_watch_targets()

    assert collected >= 1
    assert {
        "platform": "xiaohongshu",
        "profile_url": "https://www.xiaohongshu.com/user/profile/worker",
    } in bridge.calls
