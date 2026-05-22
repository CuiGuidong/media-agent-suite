"""creator benchmarking: new snapshot tables + alter creator_watch/creator_posts

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-21
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision = "202605210000"
down_revision = "202605170100"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- creator_watch: add new fields after existing columns ---
    op.add_column("creator_watch", sa.Column("avatar_url", sa.String(1024), nullable=True))
    op.alter_column("creator_watch", "avatar_url", existing_type=sa.String(1024), after_column="nickname")

    op.add_column("creator_watch", sa.Column("bio", sa.Text(), nullable=True))
    op.alter_column("creator_watch", "bio", existing_type=sa.Text(), after_column="avatar_url")

    op.add_column("creator_watch", sa.Column("followers", sa.Integer(), nullable=True))
    op.alter_column("creator_watch", "followers", existing_type=sa.Integer(), after_column="profile_url")

    op.add_column("creator_watch", sa.Column("following", sa.Integer(), nullable=True))
    op.alter_column("creator_watch", "following", existing_type=sa.Integer(), after_column="followers")

    op.add_column("creator_watch", sa.Column("total_likes", sa.Integer(), nullable=True))
    op.alter_column("creator_watch", "total_likes", existing_type=sa.Integer(), after_column="following")

    op.add_column("creator_watch", sa.Column("created_at", sa.DateTime(), nullable=True))
    op.alter_column("creator_watch", "created_at", existing_type=sa.DateTime(), after_column="last_collected_at")

    # Set created_at for existing rows
    op.execute("UPDATE creator_watch SET created_at = NOW() WHERE created_at IS NULL")

    # --- creator_posts: add new fields ---
    op.add_column("creator_posts", sa.Column("content_type", sa.String(32), nullable=True, server_default="text"))
    op.alter_column("creator_posts", "content_type", existing_type=sa.String(32), after_column="body_excerpt")

    op.add_column("creator_posts", sa.Column("body_full", sa.Text(), nullable=True))
    op.alter_column("creator_posts", "body_full", existing_type=sa.Text(), after_column="content_type")

    op.add_column("creator_posts", sa.Column("collected_at", sa.DateTime(), nullable=True))
    op.alter_column("creator_posts", "collected_at", existing_type=sa.DateTime(), after_column="raw_payload")

    # Set collected_at for existing rows
    op.execute("UPDATE creator_posts SET collected_at = NOW() WHERE collected_at IS NULL")

    # --- new table: creator_profile_snapshots ---
    op.create_table(
        "creator_profile_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("creator_watch_id", sa.Integer(), sa.ForeignKey("creator_watch.id"), nullable=False),
        sa.Column("collected_at", sa.DateTime(), nullable=False),
        sa.Column("followers", sa.Integer(), nullable=True),
        sa.Column("following", sa.Integer(), nullable=True),
        sa.Column("total_likes", sa.Integer(), nullable=True),
        sa.Column("posts_count", sa.Integer(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
    )
    op.create_index("idx_cps_watch_collected", "creator_profile_snapshots", ["creator_watch_id", "collected_at"])

    # --- new table: creator_post_snapshots ---
    op.create_table(
        "creator_post_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("creator_post_id", sa.Integer(), sa.ForeignKey("creator_posts.id"), nullable=False),
        sa.Column("collected_at", sa.DateTime(), nullable=False),
        sa.Column("views", sa.Integer(), nullable=True),
        sa.Column("likes", sa.Integer(), nullable=True),
        sa.Column("comments", sa.Integer(), nullable=True),
        sa.Column("shares", sa.Integer(), nullable=True),
        sa.Column("favorites", sa.Integer(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
    )
    op.create_index("idx_cpss_post_collected", "creator_post_snapshots", ["creator_post_id", "collected_at"])


def downgrade() -> None:
    op.drop_table("creator_post_snapshots")
    op.drop_table("creator_profile_snapshots")
    op.drop_column("creator_posts", "collected_at")
    op.drop_column("creator_posts", "body_full")
    op.drop_column("creator_posts", "content_type")
    op.drop_column("creator_watch", "created_at")
    op.drop_column("creator_watch", "total_likes")
    op.drop_column("creator_watch", "following")
    op.drop_column("creator_watch", "followers")
    op.drop_column("creator_watch", "bio")
    op.drop_column("creator_watch", "avatar_url")
