import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from apps.api.dependencies import get_browser_bridge_client, get_db_session
from packages.core.creators.service import CreatorWatchService
from packages.core.entities import (
    CreatorPostRead,
    CreatorProfileSnapshotRead,
    CreatorWatchCreate,
    CreatorWatchRead,
    CreatorWatchUpdate,
    ResolveUrlRequest,
    ResolveUrlResponse,
)
from packages.integrations.browser_bridge.client import BrowserBridgeClient

router = APIRouter()
logger = logging.getLogger(__name__)
DbSession = Annotated[Session, Depends(get_db_session)]
BridgeClient = Annotated[BrowserBridgeClient, Depends(get_browser_bridge_client)]


@router.post("/resolve-url", response_model=ResolveUrlResponse)
async def resolve_url(payload: ResolveUrlRequest, session: DbSession, bridge: BridgeClient) -> ResolveUrlResponse:
    try:
        return await CreatorWatchService(session, bridge).resolve_url(payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("", response_model=CreatorWatchRead)
async def create_creator(payload: CreatorWatchCreate, session: DbSession, bridge: BridgeClient) -> CreatorWatchRead:
    return await CreatorWatchService(session, bridge).create_watch_with_snapshot(payload)


@router.get("", response_model=list[CreatorWatchRead])
async def list_creators(session: DbSession, bridge: BridgeClient) -> list[CreatorWatchRead]:
    return CreatorWatchService(session, bridge).list_watches()


@router.get("/{creator_id}", response_model=CreatorWatchRead)
async def get_creator(creator_id: int, session: DbSession, bridge: BridgeClient) -> CreatorWatchRead:
    watch = CreatorWatchService(session, bridge).get_watch(creator_id)
    if watch is None:
        raise HTTPException(status_code=404, detail="creator watch not found")
    return watch


@router.patch("/{creator_id}", response_model=CreatorWatchRead)
async def update_creator(
    creator_id: int, payload: CreatorWatchUpdate, session: DbSession, bridge: BridgeClient
) -> CreatorWatchRead:
    service = CreatorWatchService(session, bridge)
    result = service.update_watch(creator_id, payload)
    if result is None:
        raise HTTPException(status_code=404, detail="creator watch not found")
    session.commit()
    return result


@router.delete("/{creator_id}")
async def delete_creator(creator_id: int, session: DbSession, bridge: BridgeClient) -> dict:
    deleted = CreatorWatchService(session, bridge).delete_watch(creator_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="creator watch not found")
    session.commit()
    return {"ok": True}


@router.post("/{creator_id}/collect", response_model=list[CreatorPostRead])
async def collect_creator(creator_id: int, session: DbSession, bridge: BridgeClient) -> list[CreatorPostRead]:
    posts = await CreatorWatchService(session, bridge).collect_watch(creator_id)
    if not posts:
        # Could be empty if no new posts, or creator not found
        service = CreatorWatchService(session, bridge)
        if service.get_watch(creator_id) is None:
            raise HTTPException(status_code=404, detail="creator watch not found")
    return posts


@router.get("/{creator_id}/posts")
async def list_creator_posts(
    creator_id: int,
    session: DbSession,
    bridge: BridgeClient,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> dict:
    service = CreatorWatchService(session, bridge)
    if service.get_watch(creator_id) is None:
        raise HTTPException(status_code=404, detail="creator watch not found")
    posts, total = service.list_posts(creator_id, page=page, size=size)
    return {
        "items": [CreatorPostRead.model_validate(p) for p in posts],
        "total": total,
        "page": page,
        "size": size,
    }


@router.get("/{creator_id}/snapshots", response_model=list[CreatorProfileSnapshotRead])
async def list_creator_snapshots(
    creator_id: int, session: DbSession, bridge: BridgeClient
) -> list[CreatorProfileSnapshotRead]:
    service = CreatorWatchService(session, bridge)
    if service.get_watch(creator_id) is None:
        raise HTTPException(status_code=404, detail="creator watch not found")
    return service.list_profile_snapshots(creator_id)
