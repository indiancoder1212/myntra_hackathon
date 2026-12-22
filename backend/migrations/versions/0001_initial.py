"""Initial schema baseline.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-22
"""

from typing import Union

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Domain tables will be added in subsequent, reviewed migrations.
    pass


def downgrade() -> None:
    pass
