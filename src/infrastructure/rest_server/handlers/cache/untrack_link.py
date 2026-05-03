import structlog

from application.dto.link import LinkToDeleteDTO
from application.use_cases.untrack_link import UntrackLinkUseCase
from errors.application import IntegrationError
from infrastructure.repositories.cache.link import ListLinksResponseValkeyRepository
from infrastructure.schemas.schemas import LinkResponse, RemoveLinkRequest

logger = structlog.get_logger(__name__)


class CacheInvalidatingUntrackLinkHandler:
    """Handler для обработки DELETE /links с инвалидацией кэша."""

    def __init__(
        self,
        link_cache_repository: ListLinksResponseValkeyRepository,
        use_case: UntrackLinkUseCase,
    ) -> None:
        self._link_cache_repository = link_cache_repository
        self._use_case = use_case

    async def handle(self, chat_id: int, body: RemoveLinkRequest) -> LinkResponse:
        """Обрабатывает запрос DELETE /links с инвалидацией кэша.

        Args:
            chat_id (int): id чата в телеграм, от которого поступил запрос на
                удаление ссылки
            body (RemoveLinkRequest): тело запроса

        Returns:
            LinkResponse: модель ответа API

        """
        deleted_link = await self._use_case.execute(
            link_delete_dto=LinkToDeleteDTO(url=str(body.link), chat_id=chat_id)
        )

        try:
            await self._link_cache_repository.invalidate_cache_by_chat_id(chat_id)
        except IntegrationError as e:
            logger.warning("Ошибка при инвалидации кэша", error=str(e), chat_id=chat_id)

        return LinkResponse(
            id=str(deleted_link.link.id),
            url=body.link,
            tags=deleted_link.tags,
            filters=deleted_link.filters,
        )
