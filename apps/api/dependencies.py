from collections.abc import Generator

from fastapi import Request
from sqlalchemy.orm import Session

from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage.database import get_session


def get_db_session() -> Generator[Session]:
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def get_browser_bridge_client(request: Request) -> BrowserBridgeClient:
    return request.app.state.browser_bridge_client
