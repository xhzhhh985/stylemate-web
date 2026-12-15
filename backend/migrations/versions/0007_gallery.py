"""Secondary outfit photos and searchable topics."""
from alembic import op
import sqlalchemy as sa

revision = "0007_gallery"
down_revision = "0006_follows"


def upgrade():
    op.add_column("community_outfits", sa.Column("gallery", sa.JSON, server_default="[]", nullable=False))
    op.add_column("community_outfits", sa.Column("topics", sa.String(120), server_default="", nullable=False))
    op.create_table("outfit_photos",
        sa.Column("outfit_id", sa.Integer, sa.ForeignKey("outfits.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position", sa.Integer, primary_key=True),
        sa.Column("photo", sa.String),
        sa.Column("photo_key", sa.String(32), index=True),
    )


def downgrade():
    op.drop_table("outfit_photos")
    op.drop_column("community_outfits", "topics")
    op.drop_column("community_outfits", "gallery")
