"""init.

Revision ID: a3ea61501056
Revises:
Create Date: 2026-03-20 18:38:26.020816
"""

from collections.abc import Sequence

import sqlalchemy as sa  # noqa: F401
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a3ea61501056"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
            CREATE TABLE chats (
                id UUID PRIMARY KEY,
                chat_id INT UNIQUE NOT NULL,

                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """
    )

    op.execute(
        """
            CREATE TABLE links (
                id UUID PRIMARY KEY,
                url TEXT UNIQUE NOT NULL,
                last_updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                last_polled_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                next_poll_at TIMESTAMPTZ NOT NULL,
                polls_without_update INT NOT NULL DEFAULT 0,
                processing_lease_until TIMESTAMPTZ DEFAULT NULL,

                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """
    )
    op.execute(
        """
            CREATE INDEX idx_links_next_poll_at_and_id ON links (next_poll_at, id)
        """
    )

    op.execute(
        """
            CREATE TABLE subscriptions (
                id SERIAL PRIMARY KEY,
                chat_id INT NOT NULL,
                link_url TEXT NOT NULL,

                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

            CONSTRAINT chat_id_fk FOREIGN KEY (chat_id)
                REFERENCES chats (chat_id) ON DELETE CASCADE,
            CONSTRAINT link_url_fk FOREIGN KEY (link_url)
                REFERENCES links (url) ON DELETE CASCADE,
            CONSTRAINT unique_subscription UNIQUE (chat_id, link_url)
            )
        """
    )
    op.execute("CREATE INDEX idx_link_url ON subscriptions (link_url)")

    op.execute(
        """
            CREATE TABLE tags (
                id SERIAL PRIMARY KEY,
                name VARCHAR(60) UNIQUE NOT NULL,

                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """
    )

    op.execute(
        """
            CREATE TABLE link_tags (
                tag_name VARCHAR(60) NOT NULL,
                subscription_id INT NOT NULL,

                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tag_name, subscription_id),
            CONSTRAINT tag_name_fk FOREIGN KEY (tag_name)
                REFERENCES tags (name)
                ON DELETE CASCADE
                ON UPDATE CASCADE,
            CONSTRAINT subscription_id_fk FOREIGN KEY (subscription_id)
                REFERENCES subscriptions (id)
                ON DELETE CASCADE
                ON UPDATE CASCADE
            )
        """
    )
    op.execute(
        """
            CREATE INDEX idx_subscription_id ON link_tags (subscription_id)
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION set_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at := now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """
    )

    op.execute(
        """
            CREATE TRIGGER trg_chats_updated_at
            BEFORE UPDATE ON chats
            FOR EACH ROW
            EXECUTE FUNCTION set_updated_at();
        """
    )
    op.execute(
        """
            CREATE TRIGGER trg_links_updated_at
            BEFORE UPDATE ON links
            FOR EACH ROW
            EXECUTE FUNCTION set_updated_at();
        """
    )
    op.execute(
        """
            CREATE TRIGGER trg_subscriptions_updated_at
            BEFORE UPDATE ON subscriptions
            FOR EACH ROW
            EXECUTE FUNCTION set_updated_at();
        """
    )
    op.execute(
        """
            CREATE TRIGGER trg_tags_updated_at
            BEFORE UPDATE ON tags
            FOR EACH ROW
            EXECUTE FUNCTION set_updated_at();
        """
    )
    op.execute(
        """
            CREATE TRIGGER trg_link_tags_updated_at
            BEFORE UPDATE ON link_tags
            FOR EACH ROW
            EXECUTE FUNCTION set_updated_at();
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER IF EXISTS trg_chats_updated_at ON chats")
    op.execute("DROP TRIGGER IF EXISTS trg_links_updated_at ON links")
    op.execute("DROP TRIGGER IF EXISTS trg_subscriptions_updated_at ON subscriptions")
    op.execute("DROP TRIGGER IF EXISTS trg_tags_updated_at ON tags")
    op.execute("DROP TRIGGER IF EXISTS trg_link_tags_updated_at ON link_tags")
    op.execute("DROP FUNCTION IF EXISTS set_updated_at()")

    op.execute("DROP INDEX IF EXISTS idx_subscription_id")
    op.execute("DROP INDEX IF EXISTS idx_link_url")
    op.execute("DROP INDEX IF EXISTS idx_links_next_poll_at_and_id")

    op.execute("DROP TABLE IF EXISTS link_tags")
    op.execute("DROP TABLE IF EXISTS tags")
    op.execute("DROP TABLE IF EXISTS subscriptions")
    op.execute("DROP TABLE IF EXISTS links")
    op.execute("DROP TABLE IF EXISTS chats")
