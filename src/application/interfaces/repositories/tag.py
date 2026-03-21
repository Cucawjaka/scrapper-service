from typing import Protocol


class ITagRepository(Protocol):
    """Интерфейс репозитория для работы с тегами."""

    async def add_many(self, tags: list[str]) -> None:
        """Сохраняет теги в бд.

        Метод должен вызываться из UoW.

        Args:
            tags (list[str]): список тегов для сохранения

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """

    async def get_by_chat_id_and_link_url(
        self,
        chat_id: int,
        link_url: str,
    ) -> list[str]:
        """Возвращает список тегов для подписки по chat_id и link_url."""
        ...

    async def delete(self, tag: str) -> None:
        """Удаляет тег.

        Args:
            tag (str): тег для удаления

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """

    async def update(self, old_tag: str, new_tag: str) -> None:
        """Обновляет тег.

        Args:
            old_tag (str): старыое название тега
            new_tag (str): новое название тега

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
