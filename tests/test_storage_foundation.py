from pathlib import Path

from apps.api.config import get_settings


def test_storage_models_are_importable_without_database_url(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_settings.cache_clear()

    from packages.storage import models

    assert models.Topic.__tablename__ == "topics"
    assert models.MetricSnapshot.__tablename__ == "metric_snapshots"


def test_create_db_engine_uses_mysql_database_url(monkeypatch) -> None:
    from packages.storage import database

    captured: dict[str, object] = {}

    def fake_create_engine(url: str, **kwargs: object) -> str:
        captured["url"] = url
        captured["kwargs"] = kwargs
        return "engine"

    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql+pymysql://user:password@192.168.1.10:3306/media_agent_suite?charset=utf8mb4",
    )
    get_settings.cache_clear()
    monkeypatch.setattr(database, "create_engine", fake_create_engine)

    assert database.create_db_engine() == "engine"
    assert str(captured["url"]).startswith("mysql+pymysql://")
    assert captured["kwargs"] == {"pool_pre_ping": True, "future": True}
    get_settings.cache_clear()


def test_settings_build_database_url_from_db_parts(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DB_HOST", "192.168.1.10")
    monkeypatch.setenv("DB_PORT", "3306")
    monkeypatch.setenv("DB_USER", "media_user")
    monkeypatch.setenv("DB_PASSWORD", "p@ss&word")
    monkeypatch.setenv("DB_NAME", "media_agent_suite")
    monkeypatch.setenv("DB_CHARSET", "utf8mb4")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.database_url is not None
    assert settings.database_url.startswith("mysql+pymysql://media_user:p%40ss%26word@")
    assert settings.database_url.endswith("/media_agent_suite?charset=utf8mb4")
    get_settings.cache_clear()


def test_initial_alembic_migration_exists() -> None:
    versions_dir = Path("migrations/versions")
    migration_files = [path for path in versions_dir.glob("*.py") if path.name != "__init__.py"]

    assert migration_files
