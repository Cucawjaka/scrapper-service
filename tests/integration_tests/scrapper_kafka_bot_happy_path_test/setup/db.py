import uuid

import asyncpg
from pydantic import SecretStr

from application.dto.link import LinkDTO, LinkPollStateDTO
from config import DatabaseConfig

DB_HOST = "127.0.0.1"
DB_PORT = 15432
DB_NAME = "scrapper"
DB_USER = "postgres"
DB_PASSWORD = "secret"  # noqa: S105


async def add_link(link: LinkDTO, poll_state: LinkPollStateDTO) -> None:
    """Сохраняет ссылку в бд."""
    config = DatabaseConfig(
        db_host=DB_HOST,
        db_port=DB_PORT,
        db_name=DB_NAME,
        db_password=SecretStr(DB_PASSWORD),
        db_user=DB_USER,
    )
    pool = await asyncpg.create_pool(dsn=config.asyncpg_url)

    try:
        async with pool.acquire() as connection:
            await connection.execute(
                """
                    INSERT INTO chats(id, chat_id)
                    VALUES ($1, $2)
                    ON CONFLICT (chat_id) DO NOTHING
                """,
                uuid.uuid4(),
                link.chat_id,
            )

            await connection.execute(
                """
                    INSERT INTO links(
                        id,
                        url,
                        last_updated_at,
                        last_polled_at,
                        next_poll_at,
                        polls_without_update,
                        processing_lease_until
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT (url) DO UPDATE
                    SET
                        last_updated_at = EXCLUDED.last_updated_at,
                        last_polled_at = EXCLUDED.last_polled_at,
                        next_poll_at = EXCLUDED.next_poll_at,
                        polls_without_update = EXCLUDED.polls_without_update,
                        processing_lease_until = EXCLUDED.processing_lease_until
                """,
                link.link.id,
                link.link.url,
                poll_state.last_updated_at,
                poll_state.last_polled_at,
                poll_state.next_poll_at,
                poll_state.polls_without_update,
                None,
            )

            await connection.fetchval(
                """
                    INSERT INTO subscriptions(chat_id, link_url)
                    VALUES ($1, $2)
                    ON CONFLICT (chat_id, link_url) DO UPDATE
                    SET link_url = EXCLUDED.link_url
                    RETURNING id
                """,
                link.chat_id,
                link.link.url,
            )
    finally:
        await pool.close()
