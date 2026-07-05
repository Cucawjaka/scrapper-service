import structlog
from pydantic import HttpUrl

from application.use_cases.list_links import ListLinksUseCase
from errors.application import IntegrationError
from infrastructure.repositories.cache.link import ListLinksResponseValkeyRepository
from infrastructure.schemas.schemas import LinkResponse, ListLinksResponse

logger = structlog.get_logger(__name__)


class CachedListLinksHandler:
    """Handler для обработки GET /links с использованием кэша."""

    def __init__(
        self,
        link_cache_repository: ListLinksResponseValkeyRepository,
        use_case: ListLinksUseCase,
    ) -> None:
        self._link_cache_repository = link_cache_repository
        self._use_case = use_case

    async def handle(self, chat_id: int) -> ListLinksResponse:
        """Обрабатывает запрос GET /links с использованием кэша.

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            ListLinksResponse: модель ответа API

        """
        try:
            cached_response = await self._link_cache_repository.get_links_by_chat_id(
                chat_id
            )
        except IntegrationError as e:
            logger.warning(
                "Ошибка при получении кэшированного ответа",
                error=str(e),
                chat_id=chat_id,
            )
            cached_response = None

        if cached_response is not None:
            return cached_response

        links = await self._use_case.execute(chat_id=chat_id)
        response = ListLinksResponse(
            links=[
                LinkResponse(
                    id=str(link.link.id),
                    url=HttpUrl(link.link.url),
                    tags=link.tags,
                    filters=link.filters,
                )
                for link in links
            ],
            size=len(links),
        )

        try:
            await self._link_cache_repository.set_links_by_chat_id(chat_id, response)
        except IntegrationError as e:
            logger.warning(
                "Ошибка при сохранении ответа в кэш", error=str(e), chat_id=chat_id
            )

        return response
