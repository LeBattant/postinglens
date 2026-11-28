"""api key rate limit bucket

Revision ID: f1b08b7ab267
Revises: 129c641b616d
Create Date: 2026-11-28 11:16:20.026154

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f1b08b7ab267"
down_revision: str | Sequence[str] | None = "129c641b616d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("api_keys", sa.Column("rate_tokens", sa.Float(), nullable=True))
    op.add_column(
        "api_keys", sa.Column("rate_updated_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("api_keys", "rate_updated_at")
    op.drop_column("api_keys", "rate_tokens")
