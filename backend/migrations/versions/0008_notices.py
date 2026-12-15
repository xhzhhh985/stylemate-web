"""Per-account interaction inbox."""
from alembic import op
import sqlalchemy as sa

revision = "0008_notices"
down_revision = "0007_gallery"


def upgrade():
    op.create_table("notices",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("recipient_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("post_id", sa.Integer, sa.ForeignKey("community_outfits.id", ondelete="CASCADE")),
        sa.Column("comment_id", sa.Integer, sa.ForeignKey("post_comments.id", ondelete="CASCADE")),
        sa.Column("kind", sa.String(12), nullable=False),
        sa.Column("seen", sa.Boolean, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sqlite_autoincrement=True)
    op.create_index("ix_inbox", "notices", ["recipient_id", "id"])


def downgrade():
    op.drop_table("notices")
