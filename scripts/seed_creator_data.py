#!/usr/bin/env python3
"""Seed the database with Chinese platform creator profiles.

Profile URLs are REAL. Metrics are NOT seeded — they get populated
by the first real collect via browser-bridge.

Run: .venv/bin/python scripts/seed_creator_data.py
"""

import sys
import os
from datetime import datetime, timedelta
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from packages.storage.database import get_engine
from packages.storage.models import (
    CreatorWatch, CreatorProfileSnapshot, CreatorPost, CreatorPostSnapshot,
)
from sqlalchemy.orm import Session


CREATORS = [
    {
        "platform_code": "xiaohongshu",
        "nickname": "程晓玥",
        "bio": None,
        "profile_url": "https://www.xiaohongshu.com/user/profile/58da447d6a6a694efe12732c",
    },
    {
        "platform_code": "bilibili",
        "nickname": "老番茄",
        "bio": None,
        "profile_url": "https://space.bilibili.com/546195",
    },
    {
        "platform_code": "douyin",
        "nickname": "张同学",
        "bio": None,
        "profile_url": "https://www.douyin.com/user/MS4wLjABAAAAB1fW2xAktR_hBk36bxCPJSWPLyRQFebyrQqcEM6EvfqOD6gbI7ZW5sGIdEamuz0j?from_tab_name=main",
    },
    {
        "platform_code": "zhihu",
        "nickname": "张佳玮",
        "bio": None,
        "profile_url": "https://www.zhihu.com/people/zhang-jia-wei",
    },
    {
        "platform_code": "weibo",
        "nickname": "回忆专用小马甲",
        "bio": None,
        "profile_url": "https://weibo.com/u/3217179555",
    },
    {
        "platform_code": "x",
        "nickname": "阑夕",
        "bio": None,
        "profile_url": "https://x.com/foxshuo",
    },
]


def seed():
    engine = get_engine()
    with Session(engine) as session:
        existing = session.query(CreatorWatch).count()
        if existing > 0:
            print(f"Found {existing} existing creators. Clearing old data...")
            session.query(CreatorPostSnapshot).delete()
            session.query(CreatorProfileSnapshot).delete()
            session.query(CreatorPost).delete()
            session.query(CreatorWatch).delete()
            session.commit()

        now = datetime.utcnow()

        for creator_data in CREATORS:
            watch = CreatorWatch(
                platform_code=creator_data["platform_code"],
                nickname=creator_data["nickname"],
                avatar_url=None,
                bio=creator_data["bio"],
                profile_url=creator_data["profile_url"],
                followers=None,
                following=None,
                total_likes=None,
                status="active",
                last_collected_at=None,
                created_at=now,
            )
            session.add(watch)
            session.flush()
            print(f"  Created: {watch.nickname} ({watch.platform_code}) -> {watch.profile_url}")

        session.commit()
        print(f"\nDone! Seeded {len(CREATORS)} creators with real profile URLs.")
        print("Metrics are empty — run POST /api/creators/{id}/collect to populate from browser-bridge.")


if __name__ == "__main__":
    seed()
