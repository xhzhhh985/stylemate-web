"""Account follow relationships."""
from alembic import op
import sqlalchemy as sa


revision = "0006_follows"
down_revision = "0005_comments"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "follows",
        sa.Column("follower_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("author_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.CheckConstraint("follower_id <> author_id", name="ck_follow_not_self"),
    )
    op.create_index("ix_follows_author", "follows", ["author_id", "follower_id"])


def downgrade():
    op.drop_table("follows")
