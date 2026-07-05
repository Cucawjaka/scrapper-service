import asyncio
import os
import random
import uuid
from datetime import UTC, datetime, timedelta

import asyncpg

DB_HOST = os.environ["DB_HOST"]
DB_PORT = os.environ["DB_PORT"]
DB_NAME = os.environ["DB_NAME"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]

CHATS_COUNT = int(os.getenv("LOAD_TEST_CHATS_COUNT", "1000"))

LINKS_PER_CHAT = int(os.getenv("LOAD_TEST_LINKS_PER_CHAT", "100"))

BATCH_SIZE = int(os.getenv("LOAD_TEST_BATCH_SIZE", "5000"))
CHAT_ID_START = int(os.getenv("LOAD_TEST_CHAT_ID_START", "1000000"))

MIN_LINKS_PER_CHAT = int(LINKS_PER_CHAT * 0.9)
MAX_LINKS_PER_CHAT = int(LINKS_PER_CHAT * 1.1)
RANDOM_SEED = 42
URL_PREFIX = "https://github.com"


ChatRow = tuple[uuid.UUID, int]
LinkRow = tuple[uuid.UUID, str, datetime, datetime, datetime, int, datetime | None]
SubscriptionRow = tuple[int, str]


def asyncpg_url() -> str:
    """Формирует ссылку для подключения к БД через драйвер asyncpg."""
    return f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


def generate_link_counts() -> list[int]:
    """Генерирует количество ссылок для каждого чата с разбросом около 100."""
    rng = random.Random(RANDOM_SEED)

    return [
        rng.randint(MIN_LINKS_PER_CHAT, MAX_LINKS_PER_CHAT) for _ in range(CHATS_COUNT)
    ]


def generate_rows() -> tuple[list[ChatRow], list[LinkRow], list[SubscriptionRow]]:
    """Генерирует строки для таблиц chats, links и subscriptions."""
    rng = random.Random(RANDOM_SEED)
    now = datetime.now(tz=UTC)

    chat_rows: list[ChatRow] = []
    link_rows: list[LinkRow] = []
    subscription_rows: list[SubscriptionRow] = []

    link_counts = generate_link_counts()

    for chat_index, links_count in enumerate(link_counts):
        chat_id = CHAT_ID_START + chat_index
        chat_rows.append((uuid.uuid4(), chat_id))

        for link_index in range(links_count):
            link_id = uuid.uuid4()
            url = f"{URL_PREFIX}/chat-{chat_id}/link-{link_index}"

            last_updated_at = now - timedelta(minutes=rng.randint(0, 60 * 24 * 7))
            last_polled_at = now - timedelta(minutes=rng.randint(0, 60))
            next_poll_at = now + timedelta(minutes=rng.randint(1, 30))
            polls_without_update = rng.randint(0, 5)

            link_rows.append(
                (
                    link_id,
                    url,
                    last_updated_at,
                    last_polled_at,
                    next_poll_at,
                    polls_without_update,
                    None,
                )
            )

            subscription_rows.append((chat_id, url))

    return chat_rows, link_rows, subscription_rows


async def copy_chats(connection: asyncpg.Connection, chat_rows: list[ChatRow]) -> None:
    """Сохраняет чаты в БД."""
    await connection.copy_records_to_table(
        "chats",
        records=chat_rows,
        columns=["id", "chat_id"],
    )


async def copy_links(connection: asyncpg.Connection, link_rows: list[LinkRow]) -> None:
    """Сохраняет ссылки в БД."""
    await connection.copy_records_to_table(
        "links",
        records=link_rows,
        columns=[
            "id",
            "url",
            "last_updated_at",
            "last_polled_at",
            "next_poll_at",
            "polls_without_update",
            "processing_lease_until",
        ],
    )


async def copy_subscriptions(
    connection: asyncpg.Connection, subscription_rows: list[SubscriptionRow]
) -> None:
    """Сохраняет подписки в БД."""
    await connection.copy_records_to_table(
        "subscriptions",
        records=subscription_rows,
        columns=["chat_id", "link_url"],
    )


async def main() -> None:
    """Генерирует нагрузочные данные в БД."""
    chat_rows, link_rows, subscription_rows = generate_rows()

    connection = await asyncpg.connect(dsn=asyncpg_url())

    try:
        async with connection.transaction():
            await connection.execute(
                """
                TRUNCATE TABLE subscriptions, links, chats
                RESTART IDENTITY CASCADE
                """
            )

            await copy_chats(connection, chat_rows)
            await copy_links(connection, link_rows)
            await copy_subscriptions(connection, subscription_rows)

    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(main())
