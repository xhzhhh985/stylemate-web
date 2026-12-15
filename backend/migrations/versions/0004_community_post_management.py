"""post_management

Revision ID: 0004_community
Revises: 0003_wardrobe
"""
from alembic import op
import sqlalchemy as sa


revision = '0004_community'
down_revision = '0003_wardrobe'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('withdrawn_images',
        sa.Column('url', sa.String(500), primary_key=True),
        sa.Column('post_id', sa.Integer(), sa.ForeignKey('community_outfits.id', ondelete='CASCADE'), nullable=False)
    )
    op.create_index('ix_withdrawn_images_post_id', 'withdrawn_images', ['post_id'])
    op.create_table('post_reactions',
        sa.Column('post_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(length=10), nullable=False),
        sa.ForeignKeyConstraint(['post_id'], ['community_outfits.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('post_id', 'user_id', 'kind')
    )
    op.add_column('community_outfits', sa.Column('withdrawn', sa.Boolean(), server_default='0', nullable=False))


def downgrade() -> None:
    op.drop_column('community_outfits', 'withdrawn')
    op.drop_table('post_reactions')
    op.drop_table('withdrawn_images')
