import asyncio

from apps.api.config import get_settings
from apps.api.dependencies import get_browser_bridge_client
from packages.core.trending.service import TrendingService
from packages.storage.database import get_session


def collect_trending() -> int:
    session = get_session()
    try:
        settings = get_settings()
        service = TrendingService(
            session=session,
            bridge_client=get_browser_bridge_client(),
            llm_base_url=settings.llm_base_url,
            llm_api_key=settings.llm_api_key,
            llm_model=settings.llm_model,
        )
        count = asyncio.run(service.collect_all())
        return count
    finally:
        session.close()
