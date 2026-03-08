import structlog

from application.dto.link import LinkToSaveDTO
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.services.polling import PollingService
from errors.application import ChatDoesNotExistError

logger = structlog.getLogger(__name__)


class TrackLinkUseCase:
    """Use case для добавления ссылки в отслеживание."""

    def __init__(
        self,
        link_repository: ILinkRepository,
        chat_repository: IChatRepository,
        polling_service: PollingService,
    ) -> None:
        self._link_repository = link_repository
        self._chat_repository = chat_repository
        self._polling_service = polling_service

    async def execute(self, link: LinkToSaveDTO) -> None:
        """Добавляет ссылку в отслеживание.

        Args:
            link (LinkToSaveDTO): DTO с информацией о ссылке для отслеживания

        Raises:
            ChatDoesNotExistError: при попытке добавить ссылку для чата, который не
                существует
            LinkIsAlreadyTrackedError: при попытке добавить ссылку, которая уже
                отслеживается для чата
            IntegrationError: при ошибках интеграции с внешними сервисами
            LinkIsNotSupportedError: при попытке создания неподдерживаемой ссылки
            LinkIsIncorrectError: при некорректной ссылке

        """
        if not await self._chat_repository.is_exists(chat_id=link.chat_id):
            msg = f"Чат с id {link.chat_id} не существует"
            raise ChatDoesNotExistError(msg=msg)

        await self._polling_service.check_link(link.link)

        await self._link_repository.add(link)
        logger.info("Ссылка успешно добавлена в отслеживание", link=link.link)
