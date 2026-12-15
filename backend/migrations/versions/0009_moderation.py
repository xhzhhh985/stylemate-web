"""Moderation permissions, content state and report history."""
from alembic import op
import sqlalchemy as sa

revision = "0009_moderation"
down_revision = "0008_notices"


def upgrade():
    op.add_column("users", sa.Column("is_admin", sa.Boolean, nullable=False, server_default="0"))
    op.add_column("community_outfits", sa.Column("moderation", sa.String(200), nullable=False, server_default=""))
    op.add_column("post_comments", sa.Column("hidden", sa.Boolean, nullable=False, server_default="0"))
    op.create_table("reviews",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("actor_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("post_id", sa.Integer, sa.ForeignKey("community_outfits.id", ondelete="SET NULL")),
        sa.Column("comment_id", sa.Integer),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("reason", sa.String(200), nullable=False),
        sa.Column("resolved", sa.Boolean, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()))


def downgrade():
    op.drop_table("reviews")
    op.drop_column("post_comments", "hidden")
    op.drop_column("community_outfits", "moderation")
    op.drop_column("users", "is_admin")
