import asyncpg

from errors.application import IntegrationError
from infrastructure.metrics.metrics import observe_request_duration


class TagSQLRepository:
    """Репозиторий для работы с тегами."""

    def __init__(self, connection: asyncpg.Connection) -> None:
        self._connection = connection

    @observe_request_duration(scope="database", scope_type="tags.add_many")
    async def add_many(self, tags: list[str]) -> None:
        """Сохраняет теги в бд.

        Метод должен вызываться из UoW.

        Args:
            tags (list[str]): список тегов для сохранения

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        unique_tags = set(tags)
        if not unique_tags:
            return

        try:
            values_sql = ", ".join(f"(${i})" for i in range(1, len(unique_tags) + 1))

            await self._connection.execute(
                f"""
                    INSERT INTO tags(name)
                    VALUES {values_sql}
                    ON CONFLICT (name) DO NOTHING
                """,  # noqa: S608
                *unique_tags,
            )
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(
        scope="database", scope_type="tags.get_by_chat_id_and_link_url"
    )
    async def get_by_chat_id_and_link_url(
        self,
        chat_id: int,
        link_url: str,
    ) -> list[str]:
        """Возвращает список тегов для подписки по chat_id и link_url."""
        try:
            rows = await self._connection.fetch(
                """
                    SELECT l_t.tag_name
                    FROM link_tags l_t
                    JOIN subscriptions s ON s.id = l_t.subscription_id
                    WHERE s.chat_id = $1 AND s.link_url = $2
                """,
                chat_id,
                link_url,
            )
            return [row["tag_name"] for row in rows]
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="tags.delete")
    async def delete(self, tag: str) -> None:
        """Удаляет тег.

        Args:
            tag (str): тег для удаления

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            await self._connection.execute("DELETE FROM tags WHERE name = $1", tag)
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="tags.update")
    async def update(self, old_tag: str, new_tag: str) -> None:
        """Обновляет тег.

        Args:
            old_tag (str): старыое название тега
            new_tag (str): новое название тега

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            await self._connection.execute(
                "UPDATE tags SET name = $1 WHERE name = $2", new_tag, old_tag
            )
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
