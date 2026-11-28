"""matches table

Revision ID: 129c641b616d
Revises: 54c2b88ce8a2
Create Date: 2026-11-27 15:31:38.613336

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "129c641b616d"
down_revision: str | Sequence[str] | None = "54c2b88ce8a2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "matches",
        sa.Column("posting_id", sa.Uuid(), nullable=False),
        sa.Column("profile_id", sa.Uuid(), nullable=False),
        sa.Column("extraction_id", sa.Uuid(), nullable=False),
        sa.Column("overall", sa.Integer(), nullable=False),
        sa.Column("scores", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("explanation_error", sa.Text(), nullable=True),
        sa.Column("prompt_version", sa.String(length=50), nullable=True),
        sa.Column("model", sa.String(length=100), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["extraction_id"],
            ["extractions.id"],
            name=op.f("fk_matches_extraction_id_extractions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["posting_id"],
            ["postings.id"],
            name=op.f("fk_matches_posting_id_postings"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["profile_id"],
            ["profiles.id"],
            name=op.f("fk_matches_profile_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_matches")),
    )
    op.create_index(op.f("ix_matches_extraction_id"), "matches", ["extraction_id"], unique=False)
    op.create_index(
        "ix_matches_posting_id_created_at", "matches", ["posting_id", "created_at"], unique=False
    )
    op.create_index(op.f("ix_matches_profile_id"), "matches", ["profile_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_matches_profile_id"), table_name="matches")
    op.drop_index("ix_matches_posting_id_created_at", table_name="matches")
    op.drop_index(op.f("ix_matches_extraction_id"), table_name="matches")
    op.drop_table("matches")
