from collections.abc import Generator

from sqlalchemy.orm import Session

from apps.api.config import get_settings
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage.database import get_session


def get_db_session() -> Generator[Session]:
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def get_browser_bridge_client() -> BrowserBridgeClient:
    settings = get_settings()
    return BrowserBridgeClient(
        base_url=settings.browser_bridge_base_url,
        timeout_seconds=settings.browser_bridge_timeout_seconds,
    )
