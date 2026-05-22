from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.config import get_settings
from apps.api.routes import ai, content, creators, health, metrics, operations, publishing, topics, trending
from packages.integrations.browser_bridge.client import BrowserBridgeClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.browser_bridge_client = BrowserBridgeClient(
        base_url=settings.browser_bridge_base_url,
        timeout_seconds=settings.browser_bridge_timeout_seconds,
    )
    yield
    await app.state.browser_bridge_client.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="media-agent-suite",
        description="AI self-media operation workspace",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[0-1])\.\d+\.\d+)(:\d+)?",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(topics.router, prefix="/api/topics", tags=["topics"])
    app.include_router(content.router, prefix="/api", tags=["content"])
    app.include_router(publishing.router, prefix="/api/publish-tasks", tags=["publishing"])
    app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])
    app.include_router(creators.router, prefix="/api/creators", tags=["creators"])
    app.include_router(trending.router, prefix="/api/trending", tags=["trending"])
    app.include_router(operations.router, prefix="/api", tags=["operations"])
    app.include_router(ai.router, prefix="/api", tags=["ai"])
    return app


app = create_app()
