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


def test_trending_list(client: TestClient) -> None:
    response = client.get("/api/trending")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "size" in data
    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)


def test_trending_categories(client: TestClient) -> None:
    response = client.get("/api/trending/categories")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_trending_keywords_crud(client: TestClient) -> None:
    # Create with unique keyword to avoid conflicts with seeded data
    created = client.post("/api/trending/keywords", json={"keyword": "test_unique_kw_42"})
    assert created.status_code == 200
    kw = created.json()
    assert kw["keyword"] == "test_unique_kw_42"
    assert kw["is_active"] is True

    # List
    listed = client.get("/api/trending/keywords")
    assert listed.status_code == 200
    assert any(k["keyword"] == "test_unique_kw_42" for k in listed.json())

    # Delete
    deleted = client.delete(f"/api/trending/keywords/{kw['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["ok"] is True

    # Verify deleted
    listed = client.get("/api/trending/keywords")
    assert not any(k["keyword"] == "test_unique_kw_42" for k in listed.json())


def test_trending_keyword_not_found(client: TestClient) -> None:
    response = client.delete("/api/trending/keywords/99999")
    assert response.status_code == 404


def test_trending_item_not_found(client: TestClient) -> None:
    response = client.get("/api/trending/99999")
    assert response.status_code == 404


def test_trending_convert_to_topic_not_found(client: TestClient) -> None:
    response = client.post("/api/trending/99999/to-topic")
    assert response.status_code == 404


def test_trending_status(client: TestClient) -> None:
    response = client.get("/api/trending/status")
    assert response.status_code == 200
    data = response.json()
    assert "last_collected_at" in data
