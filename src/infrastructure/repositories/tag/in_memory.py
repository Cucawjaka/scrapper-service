from typing import ClassVar

from errors.application import IntegrationError
from infrastructure.repositories.in_memory_storage import (
    chat_and_link_to_tags,
    registered_tags,
)


class TagInMemoryRepository:
    """Репозиторий для работы с тегами в памяти."""

    _registered_tags: ClassVar[set[str]] = registered_tags
    _chat_and_link_to_tags: ClassVar[dict[tuple[int, str], set[str]]] = (
        chat_and_link_to_tags
    )

    async def add_many(self, tags: list[str]) -> None:
        """Сохраняет теги в in-memory реестр."""
        self._registered_tags.update(tags)

    async def get_by_chat_id_and_link_url(
        self,
        chat_id: int,
        link_url: str,
    ) -> list[str]:
        """Возвращает список тегов для подписки по chat_id и link_url."""
        key = (chat_id, link_url)
        return list(self._chat_and_link_to_tags.get(key, set()))

    async def delete(self, tag: str) -> None:
        """Удаляет тег из реестра и всех подписок."""
        self._registered_tags.discard(tag)

        for subscription_tags in self._chat_and_link_to_tags.values():
            subscription_tags.discard(tag)

    async def update(self, old_tag: str, new_tag: str) -> None:
        """Обновляет тег во всех хранилищах."""
        if old_tag == new_tag or old_tag not in self._registered_tags:
            return

        if new_tag in self._registered_tags:
            msg = f"Тег {new_tag} уже существует"
            raise IntegrationError(msg=msg)

        self._registered_tags.remove(old_tag)
        self._registered_tags.add(new_tag)

        for subscription_tags in self._chat_and_link_to_tags.values():
            if old_tag not in subscription_tags:
                continue
            subscription_tags.remove(old_tag)
            subscription_tags.add(new_tag)
