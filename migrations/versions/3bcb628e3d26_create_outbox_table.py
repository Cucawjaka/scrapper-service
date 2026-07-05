"""create outbox table.

Revision ID: 3bcb628e3d26
Revises: a3ea61501056
Create Date: 2026-04-01 01:10:51.660839

"""

from collections.abc import Sequence

import sqlalchemy as sa  # noqa: F401
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3bcb628e3d26"
down_revision: str | Sequence[str] | None = "a3ea61501056"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
            CREATE TABLE notifications_outbox (
                id SERIAL PRIMARY KEY,
                payload JSONB NOT NULL,
                is_processed BOOLEAN NOT NULL DEFAULT FALSE,

                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """
    )

    op.execute(
        """
            CREATE INDEX idx_is_processed
            ON notifications_outbox (id)
            WHERE is_processed = FALSE
        """
    )

    op.execute(
        """
            CREATE TRIGGER trg_notifications_outbox_updated_at
            BEFORE UPDATE ON notifications_outbox
            FOR EACH ROW
            EXECUTE FUNCTION set_updated_at();
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        """
            DROP TRIGGER IF EXISTS trg_notifications_outbox_updated_at
            ON notifications_outbox
        """
    )

    op.execute("DROP INDEX IF EXISTS idx_is_processed")

    op.execute("DROP TABLE IF EXISTS notifications_outbox")
