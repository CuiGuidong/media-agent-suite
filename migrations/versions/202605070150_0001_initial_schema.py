"""Initial schema.

Revision ID: 202605070150
Revises:
Create Date: 2026-05-07 01:50:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202605070150"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "platforms",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_platforms_code"), "platforms", ["code"], unique=True)

    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_url", sa.String(length=1024), nullable=True),
        sa.Column("target_audience", sa.String(length=512), nullable=True),
        sa.Column("angle", sa.Text(), nullable=True),
        sa.Column("platform_fit", sa.JSON(), nullable=True),
        sa.Column("heat_score", sa.Integer(), nullable=True),
        sa.Column("value_score", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "creator_watch",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("platform_code", sa.String(length=64), nullable=False),
        sa.Column("nickname", sa.String(length=128), nullable=False),
        sa.Column("profile_url", sa.String(length=1024), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("last_collected_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_creator_watch_platform_code"), "creator_watch", ["platform_code"], unique=False)

    op.create_table(
        "operation_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("actor", sa.String(length=128), nullable=False),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("target_type", sa.String(length=128), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("result", sa.String(length=64), nullable=False),
        sa.Column("detail", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("platform_id", sa.Integer(), nullable=False),
        sa.Column("display_name", sa.String(length=128), nullable=False),
        sa.Column("profile_url", sa.String(length=512), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("content_positioning", sa.Text(), nullable=True),
        sa.Column("allow_prepare_publish", sa.Boolean(), nullable=False),
        sa.Column("allow_auto_publish", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["platform_id"], ["platforms.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "content_drafts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("outline", sa.Text(), nullable=True),
        sa.Column("draft_text", sa.Text(), nullable=True),
        sa.Column("revision_text", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "creator_posts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_watch_id", sa.Integer(), nullable=False),
        sa.Column("platform_code", sa.String(length=64), nullable=False),
        sa.Column("post_url", sa.String(length=1024), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=True),
        sa.Column("body_excerpt", sa.Text(), nullable=True),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column("metrics", sa.JSON(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["creator_watch_id"], ["creator_watch.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_creator_posts_creator_watch_id"), "creator_posts", ["creator_watch_id"], unique=False)
    op.create_index(op.f("ix_creator_posts_platform_code"), "creator_posts", ["platform_code"], unique=False)

    op.create_table(
        "content_variants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("draft_id", sa.Integer(), nullable=False),
        sa.Column("platform_code", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=True),
        sa.Column("cover_suggestion", sa.Text(), nullable=True),
        sa.Column("image_suggestions", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["draft_id"], ["content_drafts.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_content_variants_platform_code"), "content_variants", ["platform_code"], unique=False)

    op.create_table(
        "publish_tasks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("content_variant_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("platform_code", sa.String(length=64), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("bridge_request", sa.JSON(), nullable=True),
        sa.Column("bridge_response", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"]),
        sa.ForeignKeyConstraint(["content_variant_id"], ["content_variants.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_publish_tasks_platform_code"), "publish_tasks", ["platform_code"], unique=False)

    op.create_table(
        "published_posts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("publish_task_id", sa.Integer(), nullable=True),
        sa.Column("platform_code", sa.String(length=64), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("post_url", sa.String(length=1024), nullable=False),
        sa.Column("external_post_id", sa.String(length=256), nullable=True),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column("title", sa.String(length=512), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"]),
        sa.ForeignKeyConstraint(["publish_task_id"], ["publish_tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_published_posts_platform_code"), "published_posts", ["platform_code"], unique=False)

    op.create_table(
        "metric_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("published_post_id", sa.Integer(), nullable=False),
        sa.Column("collected_at", sa.DateTime(), nullable=False),
        sa.Column("views", sa.Integer(), nullable=True),
        sa.Column("likes", sa.Integer(), nullable=True),
        sa.Column("comments", sa.Integer(), nullable=True),
        sa.Column("shares", sa.Integer(), nullable=True),
        sa.Column("favorites", sa.Integer(), nullable=True),
        sa.Column("followers", sa.Integer(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["published_post_id"], ["published_posts.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_metric_snapshots_collected_at"), "metric_snapshots", ["collected_at"], unique=False)
    op.create_index(
        op.f("ix_metric_snapshots_published_post_id"),
        "metric_snapshots",
        ["published_post_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_metric_snapshots_published_post_id"), table_name="metric_snapshots")
    op.drop_index(op.f("ix_metric_snapshots_collected_at"), table_name="metric_snapshots")
    op.drop_table("metric_snapshots")
    op.drop_index(op.f("ix_published_posts_platform_code"), table_name="published_posts")
    op.drop_table("published_posts")
    op.drop_index(op.f("ix_publish_tasks_platform_code"), table_name="publish_tasks")
    op.drop_table("publish_tasks")
    op.drop_index(op.f("ix_content_variants_platform_code"), table_name="content_variants")
    op.drop_table("content_variants")
    op.drop_index(op.f("ix_creator_posts_platform_code"), table_name="creator_posts")
    op.drop_index(op.f("ix_creator_posts_creator_watch_id"), table_name="creator_posts")
    op.drop_table("creator_posts")
    op.drop_table("content_drafts")
    op.drop_table("accounts")
    op.drop_table("operation_logs")
    op.drop_index(op.f("ix_creator_watch_platform_code"), table_name="creator_watch")
    op.drop_table("creator_watch")
    op.drop_table("topics")
    op.drop_index(op.f("ix_platforms_code"), table_name="platforms")
    op.drop_table("platforms")
