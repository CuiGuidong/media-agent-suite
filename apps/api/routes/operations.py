from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.dependencies import get_db_session
from packages.storage import models

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]


@router.get("/accounts")
async def list_accounts(session: DbSession) -> list[dict]:
    rows = session.execute(
        select(models.Account, models.Platform)
        .join(models.Platform, models.Account.platform_id == models.Platform.id)
        .order_by(models.Platform.code.asc(), models.Account.id.desc())
    ).all()
    return [
        {
            "id": account.id,
            "platformCode": platform.code,
            "platformName": platform.name,
            "displayName": account.display_name,
            "profileUrl": account.profile_url,
            "status": account.status,
            "allowPreparePublish": account.allow_prepare_publish,
            "allowAutoPublish": account.allow_auto_publish,
        }
        for account, platform in rows
    ]


@router.get("/posts")
async def list_published_posts(session: DbSession) -> list[dict]:
    posts = session.scalars(select(models.PublishedPost).order_by(models.PublishedPost.id.desc())).all()
    return [
        {
            "id": post.id,
            "platformCode": post.platform_code,
            "accountId": post.account_id,
            "postUrl": post.post_url,
            "externalPostId": post.external_post_id,
            "publishedAt": post.published_at.isoformat() if post.published_at else None,
            "title": post.title,
            "status": post.status,
        }
        for post in posts
    ]
