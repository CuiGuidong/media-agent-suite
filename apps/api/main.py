from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.routes import content, creators, health, metrics, operations, publishing, topics, trending


def create_app() -> FastAPI:
    app = FastAPI(
        title="media-agent-suite",
        description="AI self-media operation workspace",
        version="0.1.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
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
    return app


app = create_app()
