import structlog
from pydantic import HttpUrl

from application.use_cases.list_links import ListLinksUseCase
from infrastructure.schemas.schemas import LinkResponse, ListLinksResponse

logger = structlog.get_logger(__name__)


class PlainListLinksHandler:
    """Handler для обработки GET /links без использования кэша."""

    def __init__(
        self,
        use_case: ListLinksUseCase,
    ) -> None:
        self._use_case = use_case

    async def handle(self, chat_id: int) -> ListLinksResponse:
        """Обрабатывает запрос GET /list без использования кэша.

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            LinkResponse: модель ответа API

        """
        links = await self._use_case.execute(chat_id=chat_id)
        return ListLinksResponse(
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
