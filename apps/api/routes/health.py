from fastapi import APIRouter

from apps.api.config import get_settings
from packages.integrations.browser_bridge.client import BrowserBridgeClient

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "media-agent-suite"}


@router.get("/health/browser-bridge")
async def browser_bridge_health() -> dict:
    settings = get_settings()
    client = BrowserBridgeClient(
        base_url=settings.browser_bridge_base_url,
        timeout_seconds=settings.browser_bridge_timeout_seconds,
    )
    return await client.health()
