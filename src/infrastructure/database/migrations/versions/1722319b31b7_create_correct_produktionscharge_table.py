"""create_correct_produktionscharge_table

Revision ID: 1722319b31b7
Revises: 5c9575512f89
Create Date: 2026-02-02 14:16:38.023968

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1722319b31b7'
down_revision: Union[str, Sequence[str], None] = '5c9575512f89'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create produktionscharge table with all required columns
    op.create_table(
        'produktionscharge',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('charge_number', sa.String(length=50), unique=True, nullable=False),
        sa.Column('product_name', sa.String(length=200), nullable=False),
        sa.Column('quantity', sa.Integer, nullable=False),
        sa.Column('production_line', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, default='erstellt'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('released_at', sa.DateTime(), nullable=True),
        sa.Column('released_by', sa.String(length=100), nullable=True),
        sa.Column('locked_at', sa.DateTime(), nullable=True),
        sa.Column('locked_by', sa.String(length=100), nullable=True),
        sa.Column('lock_reason', sa.String(length=500), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('completed_by', sa.String(length=100), nullable=True),
        sa.Column('completion_notes', sa.String(length=1000), nullable=True),
        sa.Column('archive_location', sa.String(length=200), nullable=True),
        sa.Column('archive_date', sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('produktionscharge')
