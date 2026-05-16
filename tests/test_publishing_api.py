from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings
from apps.api.dependencies import get_browser_bridge_client, get_db_session
from apps.api.main import create_app
from packages.storage import database, models


class FakeBrowserBridgeClient:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.calls: list[dict] = []
        self.task_id: int | None = None

    async def prepare_publish(self, platform: str, params: dict) -> dict:
        if self.task_id is not None:
            task = self.session.get(models.PublishTask, self.task_id)
            assert task is not None
            assert task.status == "preparing"
        self.calls.append({"platform": platform, "params": params})
        return {"ok": True, "checkpoint": {"awaitingManualPublish": True}}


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
def client(db_session: Session) -> Generator[tuple[TestClient, FakeBrowserBridgeClient]]:
    app = create_app()
    bridge = FakeBrowserBridgeClient(db_session)

    def override_session() -> Generator[Session]:
        yield db_session

    def override_bridge() -> FakeBrowserBridgeClient:
        return bridge

    app.dependency_overrides[get_db_session] = override_session
    app.dependency_overrides[get_browser_bridge_client] = override_bridge
    with TestClient(app) as test_client:
        yield test_client, bridge


def test_prepare_publish_task_calls_bridge_and_waits_for_human_confirm(
    client: tuple[TestClient, FakeBrowserBridgeClient],
    db_session: Session,
) -> None:
    test_client, bridge = client
    platform = db_session.scalar(select(models.Platform).where(models.Platform.code == "xiaohongshu"))
    if platform is None:
        platform = models.Platform(code="xiaohongshu", name="小红书")
        db_session.add(platform)
        db_session.flush()
    account = models.Account(platform_id=platform.id, display_name="主账号")
    topic = models.Topic(title="发布任务选题")
    db_session.add_all([account, topic])
    db_session.flush()
    draft = models.ContentDraft(topic_id=topic.id, draft_text="草稿")
    db_session.add(draft)
    db_session.flush()
    variant = models.ContentVariant(
        draft_id=draft.id,
        platform_code="xiaohongshu",
        title="发布标题",
        body="发布正文",
        tags=["tag1"],
        image_suggestions=["/tmp/image.png"],
        status="approved",
    )
    db_session.add(variant)
    db_session.flush()

    created = test_client.post(
        "/api/publish-tasks",
        json={"content_variant_id": variant.id, "account_id": account.id},
    )
    assert created.status_code == 200
    task = created.json()
    assert task["status"] == "created"
    bridge.task_id = task["id"]

    prepared = test_client.post(f"/api/publish-tasks/{task['id']}/prepare")

    assert prepared.status_code == 200
    result = prepared.json()
    assert result["status"] == "waiting_human_confirm"
    assert result["bridge_result"]["checkpoint"]["awaitingManualPublish"] is True
    assert bridge.calls == [
        {
            "platform": "xiaohongshu",
            "params": {
                "title": "发布标题",
                "content": "发布正文",
                "tags": ["tag1"],
                "imagePaths": ["/tmp/image.png"],
            },
        }
    ]

    saved_task = test_client.get(f"/api/publish-tasks/{task['id']}").json()
    assert saved_task["status"] == "waiting_human_confirm"
    assert saved_task["bridge_request"]["workflow"] == "prepare_publish_post"
