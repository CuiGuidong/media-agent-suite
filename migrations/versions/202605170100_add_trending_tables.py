"""Add trending tables.

Revision ID: 202605170100
Revises: 202605070150
Create Date: 2026-05-17 01:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202605170100"
down_revision: str | None = "202605070150"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "trending_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("platform_code", sa.String(length=64), nullable=False),
        sa.Column("external_id", sa.String(length=255), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("url", sa.String(length=1024), nullable=True),
        sa.Column("snippet", sa.Text(), nullable=True),
        sa.Column("raw_data", sa.JSON(), nullable=True),
        sa.Column("mode", sa.String(length=16), nullable=False, server_default="global"),
        sa.Column("keyword", sa.String(length=128), nullable=True),
        sa.Column("ai_category", sa.String(length=32), nullable=True),
        sa.Column("ai_score", sa.Float(), nullable=True),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("topic_id", sa.Integer(), nullable=True),
        sa.Column("collected_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_trending_items_platform_code"), "trending_items", ["platform_code"], unique=False)
    op.create_index(op.f("ix_trending_items_ai_category"), "trending_items", ["ai_category"], unique=False)
    op.create_index(op.f("ix_trending_items_collected_at"), "trending_items", ["collected_at"], unique=False)
    op.create_index(
        "ix_trending_items_platform_external",
        "trending_items",
        ["platform_code", "external_id"],
        unique=True,
    )

    op.create_table(
        "trending_categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.Column("keywords", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("auto_create_topic", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("top_n", sa.Integer(), nullable=False, server_default=sa.text("3")),
        sa.Column("score_threshold", sa.Float(), nullable=False, server_default=sa.text("80.0")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_trending_categories_name"), "trending_categories", ["name"], unique=True)

    op.create_table(
        "trending_keywords",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("keyword", sa.String(length=128), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_trending_keywords_keyword"), "trending_keywords", ["keyword"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_trending_keywords_keyword"), table_name="trending_keywords")
    op.drop_table("trending_keywords")
    op.drop_index(op.f("ix_trending_categories_name"), table_name="trending_categories")
    op.drop_table("trending_categories")
    op.drop_index("ix_trending_items_platform_external", table_name="trending_items")
    op.drop_index(op.f("ix_trending_items_collected_at"), table_name="trending_items")
    op.drop_index(op.f("ix_trending_items_ai_category"), table_name="trending_items")
    op.drop_index(op.f("ix_trending_items_platform_code"), table_name="trending_items")
    op.drop_table("trending_items")
