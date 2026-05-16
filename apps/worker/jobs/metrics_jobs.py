import asyncio

from apps.api.dependencies import get_browser_bridge_client
from packages.core.metrics.service import MetricsService
from packages.storage.database import get_session


def collect_due_post_metrics() -> int:
    session = get_session()
    try:
        service = MetricsService(session, get_browser_bridge_client())
        snapshots = asyncio.run(service.collect_due_post_metrics())
        session.commit()
        return len(snapshots)
    finally:
        session.close()
