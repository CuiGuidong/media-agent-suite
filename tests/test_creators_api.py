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
                "nickname": "对标博主",
                "metrics": {"followers": 1000, "following": 200, "likes": 2000, "postsCount": 3},
                "recentPosts": [
                    {
                        "url": "https://www.xiaohongshu.com/explore/a",
                        "title": "爆款标题",
                        "bodyExcerpt": "评论区问题",
                        "body": "完整正文内容",
                        "mediaType": "image",
                        "metrics": {"likes": 88, "views": 5000, "comments": 12, "favorites": 30},
                    }
                ],
            },
        }

    async def read_post(self, platform: str, post_url: str) -> dict:
        self.calls.append({"platform": platform, "post_url": post_url})
        return {
            "ok": True,
            "content": {
                "url": post_url,
                "title": "测试作品",
                "author": {
                    "nickname": "对标博主",
                    "profileUrl": "https://www.xiaohongshu.com/user/profile/abc",
                },
                "metrics": {"likes": 42},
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

    # Create with auto-snapshot (calls bridge internally)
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
    assert watch["nickname"] == "对标博主"
    # Auto-collected on creation
    assert watch["followers"] == 1000
    assert watch["avatar_url"] is None  # bridge doesn't return avatar in test

    # Verify initial snapshot was created
    snapshots_resp = test_client.get(f"/api/creators/{watch['id']}/snapshots")
    assert snapshots_resp.status_code == 200
    snapshots = snapshots_resp.json()
    assert len(snapshots) >= 1
    assert snapshots[0]["followers"] == 1000

    # Verify initial posts were pulled
    posts_resp = test_client.get(f"/api/creators/{watch['id']}/posts")
    assert posts_resp.status_code == 200
    posts_data = posts_resp.json()
    assert posts_data["total"] == 1
    assert posts_data["items"][0]["title"] == "爆款标题"
    assert posts_data["items"][0]["content_type"] == "image"
    assert posts_data["items"][0]["body_full"] == "完整正文内容"

    # Manual collect (should not create duplicate post, but add snapshots)
    collected = test_client.post(f"/api/creators/{watch['id']}/collect")
    assert collected.status_code == 200

    # Posts should still be 1 (dedup)
    posts_resp2 = test_client.get(f"/api/creators/{watch['id']}/posts")
    assert posts_resp2.json()["total"] == 1

    # Snapshots should now be 2 (initial + collect)
    snapshots_resp2 = test_client.get(f"/api/creators/{watch['id']}/snapshots")
    assert len(snapshots_resp2.json()) >= 2

    # Verify bridge was called for profile metrics
    profile_calls = [c for c in bridge.calls if "profile_url" in c]
    assert len(profile_calls) >= 2  # once on create, once on collect


def test_resolve_url(client: tuple[TestClient, FakeCreatorBridge]) -> None:
    test_client, bridge = client

    # Resolve a post URL
    resp = test_client.post(
        "/api/creators/resolve-url",
        json={"url": "https://www.xiaohongshu.com/explore/abc123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["platform_code"] == "xiaohongshu"
    assert data["profile_url"] == "https://www.xiaohongshu.com/user/profile/abc"
    assert data["nickname"] == "对标博主"
    assert data["followers"] == 1000


def test_resolve_url_unknown_platform(client: tuple[TestClient, FakeCreatorBridge]) -> None:
    test_client, _ = client

    resp = test_client.post(
        "/api/creators/resolve-url",
        json={"url": "https://unknown-site.com/user/123"},
    )
    assert resp.status_code == 422


def test_patch_creator(client: tuple[TestClient, FakeCreatorBridge]) -> None:
    test_client, _ = client

    created = test_client.post(
        "/api/creators",
        json={
            "platform_code": "bilibili",
            "nickname": "B站UP主",
            "profile_url": "https://space.bilibili.com/123",
        },
    )
    watch_id = created.json()["id"]

    # Update nickname and tags
    patched = test_client.patch(
        f"/api/creators/{watch_id}",
        json={"nickname": "新昵称", "tags": ["科技", "竞品"]},
    )
    assert patched.status_code == 200
    assert patched.json()["nickname"] == "新昵称"
    assert patched.json()["tags"] == ["科技", "竞品"]


def test_delete_creator(client: tuple[TestClient, FakeCreatorBridge]) -> None:
    test_client, _ = client

    created = test_client.post(
        "/api/creators",
        json={
            "platform_code": "bilibili",
            "nickname": "待删除",
            "profile_url": "https://space.bilibili.com/456",
        },
    )
    watch_id = created.json()["id"]

    deleted = test_client.delete(f"/api/creators/{watch_id}")
    assert deleted.status_code == 200
    assert deleted.json()["ok"] is True

    # Should be gone
    get_resp = test_client.get(f"/api/creators/{watch_id}")
    assert get_resp.status_code == 404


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
