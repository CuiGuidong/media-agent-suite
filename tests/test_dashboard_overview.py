from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings
from apps.api.dependencies import get_db_session
from apps.api.main import create_app
from packages.storage import database, models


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


def test_dashboard_overview_uses_real_database_counts(client: TestClient, db_session: Session) -> None:
    topic = models.Topic(title="真实总览选题", status="approved")
    db_session.add(topic)
    db_session.flush()
    draft = models.ContentDraft(topic_id=topic.id)
    db_session.add(draft)
    db_session.flush()
    variant = models.ContentVariant(
        draft_id=draft.id,
        platform_code="bilibili",
        title="B站版本",
        body="正文",
        status="approved",
    )
    db_session.add(variant)
    db_session.flush()

    response = client.get("/api/metrics/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["cards"]["topics"] >= 1
    assert data["cards"]["approvedTopics"] >= 1
    assert any(item["platform"] == "bilibili" for item in data["platformVariants"])
    assert any(item["title"] == "真实总览选题" for item in data["topics"])
