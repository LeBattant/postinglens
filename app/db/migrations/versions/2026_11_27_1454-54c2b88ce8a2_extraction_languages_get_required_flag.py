"""extraction languages get required flag

Revision ID: 54c2b88ce8a2
Revises: c4cc594fec85
Create Date: 2026-11-27 14:54:21.562295

Data migration only: no table changes. PostingRequirements.languages[] gained a `required` field
(finding F4). It has no default (strict schemas forbid them), so stored extractions without it
would fail validation when read. Every stored language gets `required: true`: extract_v1 asked
only for required languages, so that is what those rows meant.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "54c2b88ce8a2"
down_revision: str | Sequence[str] | None = "c4cc594fec85"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE extractions
        SET data = jsonb_set(
            data,
            '{languages}',
            (
                SELECT coalesce(jsonb_agg(language || '{"required": true}'::jsonb), '[]'::jsonb)
                FROM jsonb_array_elements(data -> 'languages') AS language
            )
        )
        WHERE jsonb_typeof(data -> 'languages') = 'array'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE extractions
        SET data = jsonb_set(
            data,
            '{languages}',
            (
                SELECT coalesce(jsonb_agg(language - 'required'), '[]'::jsonb)
                FROM jsonb_array_elements(data -> 'languages') AS language
            )
        )
        WHERE jsonb_typeof(data -> 'languages') = 'array'
        """
    )
