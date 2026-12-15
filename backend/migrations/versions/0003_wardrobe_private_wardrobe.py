"""private_wardrobe

Revision ID: 0003_wardrobe
Revises: 0002_community_outfits
"""
from alembic import op
import sqlalchemy as sa


revision = '0003_wardrobe'
down_revision = '0002_community_outfits'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('garments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('photo', sa.String(), nullable=True),
        sa.Column('photo_key', sa.String(length=32), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sqlite_autoincrement=True
    )
    op.create_index(op.f('ix_garments_user_id'), 'garments', ['user_id'], unique=False)
    op.create_index('ix_garments_photo_key', 'garments', ['photo_key'])
    op.create_table('outfits',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('post_id', sa.Integer(), nullable=True),
        sa.Column('photo', sa.String(), nullable=True),
        sa.Column('photo_key', sa.String(length=32), nullable=True),
        sa.ForeignKeyConstraint(['post_id'], ['community_outfits.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sqlite_autoincrement=True
    )
    op.create_index(op.f('ix_outfits_user_id'), 'outfits', ['user_id'], unique=False)
    op.create_index('ix_outfits_photo_key', 'outfits', ['photo_key'])
    op.create_table('outfit_items',
        sa.Column('outfit_id', sa.Integer(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('garment_id', sa.Integer(), nullable=True),
        sa.Column('snapshot', sa.JSON(), nullable=False),
        sa.Column('photo', sa.String(), nullable=True),
        sa.Column('photo_key', sa.String(length=32), nullable=True),
        sa.ForeignKeyConstraint(['garment_id'], ['garments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['outfit_id'], ['outfits.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('outfit_id', 'position')
    )
    op.create_index('ix_outfit_items_photo_key', 'outfit_items', ['photo_key'])
    op.add_column('user_profiles', sa.Column('wardrobe_imports', sa.JSON(), server_default='{}', nullable=False))


def downgrade() -> None:
    op.drop_column('user_profiles', 'wardrobe_imports')
    op.drop_table('outfit_items')
    op.drop_index(op.f('ix_outfits_user_id'), table_name='outfits')
    op.drop_table('outfits')
    op.drop_index(op.f('ix_garments_user_id'), table_name='garments')
    op.drop_table('garments')
