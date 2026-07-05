import random

from glide import ExpirySet, ExpiryType, GlideError
from glide.glide_client import BaseClient

from errors.application import IntegrationError
from infrastructure.metrics.metrics import observe_request_duration
from infrastructure.schemas.schemas import ListLinksResponse


class ListLinksResponseValkeyRepository:
    """Репозиторий для кэширования ответа списка ссылок в Valkey."""

    def __init__(
        self, client: BaseClient, ttl_seconds: int, ttl_jitter_ratio: float = 0.1
    ) -> None:
        self._ttl_seconds = ttl_seconds
        self._ttl_jitter_seconds = int(ttl_seconds * ttl_jitter_ratio)
        self._client = client

    def _get_key_by_chat_id(self, chat_id: int) -> str:
        return f"list-links-response:{{chat:{chat_id}}}"

    def _get_ttl_with_jitter(self) -> int:
        jitter = random.randint(
            -self._ttl_jitter_seconds,
            self._ttl_jitter_seconds,
        )

        return max(1, self._ttl_seconds + jitter)

    @observe_request_duration(scope="cache", scope_type="get list-links-response")
    async def get_links_by_chat_id(self, chat_id: int) -> ListLinksResponse | None:
        """Получает результат выполнения запроса GET /list.

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            ListLinksResponse | None: ответ с списком ссылок, если есть, иначе None

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        cache_key = self._get_key_by_chat_id(chat_id)

        try:
            result_bytes = await self._client.get(cache_key)
        except GlideError as e:
            msg = f"Ошибка при получении данных из кэша для ключа {cache_key}: {e}"
            raise IntegrationError(msg) from e

        if result_bytes is None:
            return None
        return ListLinksResponse.model_validate_json(result_bytes)

    @observe_request_duration(scope="cache", scope_type="set list-links-response")
    async def set_links_by_chat_id(
        self, chat_id: int, list_link_response: ListLinksResponse
    ) -> None:
        """Сохраняет результат выполнения запроса GET /list в кэш.

        Args:
            chat_id (int): ID чата в телеграм
            list_link_response (ListLinksResponse): ответ со списком ссылок

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        cache_key = self._get_key_by_chat_id(chat_id)

        try:
            await self._client.set(
                cache_key,
                list_link_response.model_dump_json(),
                expiry=ExpirySet(
                    ExpiryType.SEC,
                    self._get_ttl_with_jitter(),
                ),
            )
        except GlideError as e:
            msg = f"Ошибка при сохранении данных в кэш для ключа {cache_key}: {e}"
            raise IntegrationError(msg) from e

    @observe_request_duration(scope="cache", scope_type="delete list-links-response")
    async def invalidate_cache_by_chat_id(self, chat_id: int) -> None:
        """Удаляет кэш результата выполнения запроса GET /list.

        Args:
            chat_id (int): ID чата в телеграм

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        cache_key = self._get_key_by_chat_id(chat_id)

        try:
            await self._client.delete([cache_key])
        except GlideError as e:
            msg = f"Ошибка при удалении данных из кэша для ключа {cache_key}: {e}"
            raise IntegrationError(msg) from e
