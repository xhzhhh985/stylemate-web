"""Public outfit comments and replies."""
from alembic import op
import sqlalchemy as sa


revision = "0005_comments"
down_revision = "0004_community"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "post_comments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("post_id", sa.Integer, sa.ForeignKey("community_outfits.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("root_id", sa.Integer, sa.ForeignKey("post_comments.id", ondelete="CASCADE")),
        sa.Column("parent_id", sa.Integer, sa.ForeignKey("post_comments.id", ondelete="SET NULL")),
        sa.Column("body", sa.String(300)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
    )
    op.create_index("ix_comments_thread", "post_comments", ["post_id", "root_id", "id"])


def downgrade():
    op.drop_table("post_comments")
