import asyncio

from apps.api.dependencies import get_browser_bridge_client
from packages.core.creators.service import CreatorWatchService
from packages.storage.database import get_session


def collect_creator_watch_targets() -> int:
    session = get_session()
    try:
        service = CreatorWatchService(session, get_browser_bridge_client())
        collected = asyncio.run(service.collect_active_watches())
        session.commit()
        return collected
    finally:
        session.close()
