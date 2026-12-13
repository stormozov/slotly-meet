"""add exclude constraint on bookings

Revision ID: 5b6c1a6238c5
Revises: 57fe62ab2af9
Create Date: 2026-12-13 23:15:09.591544

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5b6c1a6238c5"
down_revision: str | None = "57fe62ab2af9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.execute(
        """
        ALTER TABLE bookings
        ADD CONSTRAINT bookings_no_overlap
        EXCLUDE USING gist (
            specialist_id WITH =,
            tstzrange(start_utc, end_utc) WITH &&
        )
        WHERE (status = 'ACTIVE')
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE bookings DROP CONSTRAINT IF EXISTS bookings_no_overlap")
    op.execute("DROP EXTENSION IF EXISTS btree_gist")
