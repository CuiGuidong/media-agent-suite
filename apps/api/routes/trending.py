import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from apps.api.config import get_settings
from apps.api.dependencies import get_browser_bridge_client, get_db_session
from packages.core.entities import (
    TrendingCategoryRead,
    TrendingCategoryUpdate,
    TrendingItemList,
    TrendingKeywordCreate,
    TrendingKeywordRead,
    TopicRead,
)
from packages.core.trending.service import TrendingService
from packages.integrations.browser_bridge.client import BrowserBridgeClient

router = APIRouter()
logger = logging.getLogger(__name__)
DbSession = Annotated[Session, Depends(get_db_session)]
BridgeClient = Annotated[BrowserBridgeClient, Depends(get_browser_bridge_client)]


def _get_service(session: DbSession, bridge: BridgeClient) -> TrendingService:
    settings = get_settings()
    return TrendingService(
        session=session,
        bridge_client=bridge,
        llm_base_url=settings.llm_base_url,
        llm_api_key=settings.llm_api_key,
        llm_model=settings.llm_model,
    )


@router.get("", response_model=TrendingItemList)
async def list_trending(
    session: DbSession,
    bridge: BridgeClient,
    mode: str | None = Query(None, description="global or keyword"),
    category: str | None = Query(None, description="AI category filter"),
    platform: str | None = Query(None, description="platform code filter"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort: str = Query("collected_at", description="sort field: score or collected_at"),
    order: str = Query("desc", description="asc or desc"),
) -> TrendingItemList:
    return _get_service(session, bridge).list_items(
        mode=mode, category=category, platform=platform,
        page=page, size=size, sort=sort, order=order,
    )


@router.get("/categories", response_model=list[TrendingCategoryRead])
async def list_categories(session: DbSession, bridge: BridgeClient) -> list[TrendingCategoryRead]:
    return _get_service(session, bridge).list_categories()


@router.put("/categories/{category_id}", response_model=TrendingCategoryRead)
async def update_category(
    category_id: int, payload: TrendingCategoryUpdate, session: DbSession, bridge: BridgeClient,
) -> TrendingCategoryRead:
    result = _get_service(session, bridge).update_category(category_id, payload)
    if result is None:
        raise HTTPException(status_code=404, detail="category not found")
    session.commit()
    return result


@router.get("/keywords", response_model=list[TrendingKeywordRead])
async def list_keywords(session: DbSession, bridge: BridgeClient) -> list[TrendingKeywordRead]:
    return _get_service(session, bridge).list_keywords()


@router.post("/keywords", response_model=TrendingKeywordRead)
async def create_keyword(payload: TrendingKeywordCreate, session: DbSession, bridge: BridgeClient) -> TrendingKeywordRead:
    result = _get_service(session, bridge).create_keyword(payload)
    session.commit()
    return result


@router.delete("/keywords/{keyword_id}")
async def delete_keyword(keyword_id: int, session: DbSession, bridge: BridgeClient) -> dict:
    deleted = _get_service(session, bridge).delete_keyword(keyword_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="keyword not found")
    session.commit()
    return {"ok": True}


@router.get("/status")
async def collection_status(session: DbSession, bridge: BridgeClient) -> dict:
    return _get_service(session, bridge).get_collection_status()


@router.post("/collect")
async def trigger_collect(session: DbSession, bridge: BridgeClient) -> dict:
    service = _get_service(session, bridge)
    try:
        count = await service.collect_all()
    except Exception as exc:
        logger.exception("Trending collection failed")
        session.rollback()
        raise HTTPException(status_code=500, detail=f"Collection failed: {exc}") from exc
    return {"ok": True, "collected": count}


@router.get("/{item_id}")
async def get_trending_item(item_id: int, session: DbSession, bridge: BridgeClient) -> dict:
    item = _get_service(session, bridge).get_item(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="trending item not found")
    return item.model_dump()


@router.post("/{item_id}/to-topic", response_model=TopicRead)
async def convert_to_topic(item_id: int, session: DbSession, bridge: BridgeClient) -> TopicRead:
    result = _get_service(session, bridge).convert_to_topic(item_id)
    if result is None:
        raise HTTPException(status_code=404, detail="trending item not found")
    session.commit()
    return result
