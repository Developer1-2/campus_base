"""Add hostel room fields and reservation status values

Revision ID: 0004_add_hostel_room_fields_and_reservation_status_enum
Revises: 0003_add_hostel_media
Create Date: 2026-09-17 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0004_add_hostel_room_fields_and_reservation_status_enum'
down_revision: Union[str, None] = '0003_add_hostel_media'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add new columns to hostels
    #op.add_column('hostels', sa.Column('total_rooms', sa.Integer(), nullable=True))
    #op.add_column('hostels', sa.Column('available_rooms', sa.Integer(), nullable=True, server_default=sa.text('0')))
    #op.add_column('hostels', sa.Column('contact_phone', sa.String(length=30), nullable=True))
    op.add_column('users', sa.Column('phone', sa.String(255),unique=True, nullable=False))

    # Initialize available_rooms with total_rooms where applicable
    op.execute(
        "UPDATE hostels SET available_rooms = total_rooms "
        "WHERE available_rooms IS NULL AND total_rooms IS NOT NULL"
    )

    # Correct MySQL syntax for altering column type
    op.execute(
        "ALTER TABLE hostel_reservations MODIFY COLUMN status VARCHAR(20)"
    )

        # Normalize status values
    op.execute(
        "UPDATE hostel_reservations SET status = 'confirmed' "
        "WHERE status NOT IN ('confirmed', 'completed', 'cancelled')"
    )


def downgrade() -> None:
    op.drop_column('hostels', 'contact_phone')
    op.drop_column('hostels', 'available_rooms')
    op.drop_column('hostels', 'total_rooms')
