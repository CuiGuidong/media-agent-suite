from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from apps.api.dependencies import get_browser_bridge_client, get_db_session
from packages.core.creators.service import CreatorWatchService
from packages.core.entities import CreatorPostRead, CreatorWatchCreate, CreatorWatchRead
from packages.integrations.browser_bridge.client import BrowserBridgeClient

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]
BridgeClient = Annotated[BrowserBridgeClient, Depends(get_browser_bridge_client)]


@router.post("", response_model=CreatorWatchRead)
async def create_creator(payload: CreatorWatchCreate, session: DbSession, bridge: BridgeClient) -> CreatorWatchRead:
    watch = CreatorWatchService(session, bridge).create_watch(payload)
    session.commit()
    return watch


@router.get("", response_model=list[CreatorWatchRead])
async def list_creators(session: DbSession, bridge: BridgeClient) -> list[CreatorWatchRead]:
    return CreatorWatchService(session, bridge).list_watches()


@router.get("/{creator_id}", response_model=CreatorWatchRead)
async def get_creator(creator_id: int, session: DbSession, bridge: BridgeClient) -> CreatorWatchRead:
    watch = CreatorWatchService(session, bridge).get_watch(creator_id)
    if watch is None:
        raise HTTPException(status_code=404, detail="creator watch not found")
    return watch


@router.post("/{creator_id}/collect", response_model=list[CreatorPostRead])
async def collect_creator(creator_id: int, session: DbSession, bridge: BridgeClient) -> list[CreatorPostRead]:
    posts = await CreatorWatchService(session, bridge).collect_watch(creator_id)
    if posts is None:
        raise HTTPException(status_code=404, detail="creator watch not found")
    session.commit()
    return posts


@router.get("/{creator_id}/posts", response_model=list[CreatorPostRead])
async def list_creator_posts(creator_id: int, session: DbSession, bridge: BridgeClient) -> list[CreatorPostRead]:
    if CreatorWatchService(session, bridge).get_watch(creator_id) is None:
        raise HTTPException(status_code=404, detail="creator watch not found")
    return CreatorWatchService(session, bridge).list_posts(creator_id)
