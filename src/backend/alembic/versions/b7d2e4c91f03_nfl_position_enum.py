"""nfl_position enum

Revision ID: b7d2e4c91f03
Revises: aa13f9923e9e
Create Date: 2026-12-21 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'b7d2e4c91f03'
down_revision: Union[str, Sequence[str], None] = 'aa13f9923e9e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Frozen copy of src.players.models.NFLPosition at this revision.
nfl_position = postgresql.ENUM(
    'QB', 'RB', 'FB', 'WR', 'TE', 'T', 'G', 'C',
    'DE', 'DT', 'NT', 'OLB', 'ILB', 'MLB', 'LB', 'CB', 'FS', 'SS', 'DB',
    'K', 'P', 'LS',
    name='nfl_position',
)


def upgrade() -> None:
    """Upgrade schema."""
    nfl_position.create(op.get_bind())
    op.alter_column(
        'players',
        'nfl_position',
        existing_type=sa.String(length=3),
        type_=nfl_position,
        existing_nullable=False,
        postgresql_using='nfl_position::nfl_position',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'players',
        'nfl_position',
        existing_type=nfl_position,
        type_=sa.String(length=3),
        existing_nullable=False,
        postgresql_using='nfl_position::text',
    )
    nfl_position.drop(op.get_bind())
