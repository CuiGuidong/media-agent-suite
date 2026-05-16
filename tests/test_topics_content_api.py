from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings
from apps.api.dependencies import get_db_session
from apps.api.main import create_app
from packages.storage import database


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
def client(db_session: Session) -> Generator[TestClient]:
    app = create_app()

    def override_session() -> Generator[Session]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_session
    with TestClient(app) as test_client:
        yield test_client


def test_topic_create_list_and_update_status(client: TestClient) -> None:
    created = client.post(
        "/api/topics",
        json={"title": "春季小红书选题", "source_type": "manual"},
    )

    assert created.status_code == 200
    topic = created.json()
    assert topic["id"] > 0
    assert topic["status"] == "idea"

    listed = client.get("/api/topics")
    assert listed.status_code == 200
    assert any(item["id"] == topic["id"] for item in listed.json())

    updated = client.patch(f"/api/topics/{topic['id']}/status", json={"status": "approved"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "approved"


def test_one_draft_can_have_multiple_platform_variants(client: TestClient) -> None:
    topic = client.post("/api/topics", json={"title": "多平台文案测试"}).json()

    draft_response = client.post(
        f"/api/topics/{topic['id']}/drafts",
        json={"outline": "大纲", "draft_text": "正文草稿"},
    )
    assert draft_response.status_code == 200
    draft = draft_response.json()

    xiaohongshu = client.post(
        f"/api/drafts/{draft['id']}/variants",
        json={
            "platform_code": "xiaohongshu",
            "title": "小红书标题",
            "body": "小红书正文",
            "status": "draft",
        },
    )
    weibo = client.post(
        f"/api/drafts/{draft['id']}/variants",
        json={
            "platform_code": "weibo",
            "title": "微博标题",
            "body": "微博正文",
            "status": "reviewing",
        },
    )

    assert xiaohongshu.status_code == 200
    assert weibo.status_code == 200
    assert xiaohongshu.json()["status"] == "draft"
    assert weibo.json()["status"] == "reviewing"

    variants = client.get(f"/api/variants?draft_id={draft['id']}")
    assert variants.status_code == 200
    assert {item["platform_code"] for item in variants.json()} == {"xiaohongshu", "weibo"}

    approved = client.patch(
        f"/api/variants/{xiaohongshu.json()['id']}/status",
        json={"status": "approved"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
