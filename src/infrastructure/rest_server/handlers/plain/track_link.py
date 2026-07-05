import structlog

from application.dto.link import LinkDTO
from application.factories.link import LinkFactory
from application.use_cases.track_link import TrackLinkUseCase
from infrastructure.schemas.schemas import AddLinkRequest, LinkResponse

logger = structlog.get_logger(__name__)


class PlainTrackLinkHandler:
    """Handler для обработки POST /links без инвалидации кэша."""

    def __init__(
        self,
        link_factory: LinkFactory,
        use_case: TrackLinkUseCase,
    ) -> None:
        self._link_factory = link_factory
        self._use_case = use_case

    async def handle(self, chat_id: int, body: AddLinkRequest) -> LinkResponse:
        """Обрабатывает запрос POST /links без инвалидации кэша.

        Args:
            chat_id (int): id чата в телеграм, от которого поступил запрос на
                отслеживание ссылки
            body (AddLinkRequest): тело запроса

        Returns:
            LinkResponse: модель ответа API

        """
        link = LinkDTO(
            link=self._link_factory.create(str_link=str(body.link)),
            tags=body.tags,
            chat_id=chat_id,
        )

        await self._use_case.execute(link=link)

        return LinkResponse(
            id=str(link.link.id), url=body.link, tags=body.tags, filters=body.filters
        )
