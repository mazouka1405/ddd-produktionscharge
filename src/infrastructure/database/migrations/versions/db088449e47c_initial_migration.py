"""Initial migration for Produktionscharge database"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from src.infrastructure.database.database import Base


# revision identifiers, used by Alembic.
revision: str = "db088449e47c"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial database schema"""
    # Create produktionscharge table
    op.create_table(
        "produktionscharge",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("charge_number", sa.String(length=50), unique=True, nullable=False),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column("quantity", sa.Integer, nullable=False),
        sa.Column("production_line", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, default="erstellt"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("leased_at", sa.DateTime(), nullable=True),
        sa.Column("leased_by", sa.String(length=100), nullable=True),
    )
