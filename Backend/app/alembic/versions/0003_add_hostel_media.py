"""Add hostel media columns

Revision ID: 0003_add_hostel_media
Revises: 0002_add_product_image
Create Date: 2026-09-12 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0003_add_hostel_media'
down_revision: Union[str, None] = '0002_add_product_image'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('hostels', sa.Column('image_urls', sa.JSON(), nullable=True))
    op.add_column('hostels', sa.Column('video_url', sa.String(255), nullable=True))


def downgrade() -> None:
    op.drop_column('hostels', 'video_url')
    op.drop_column('hostels', 'image_urls')
