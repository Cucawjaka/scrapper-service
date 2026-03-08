import structlog

from application.dto.link import LinkToDeleteDTO
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from domain.links.abstract import AbstractLink
from errors.application import LinkDoesNotExistError, NotFoundError

logger = structlog.getLogger(__name__)


class UntrackLinkUseCase:
    """Use case для удаления ссылки из отслеживания."""

    def __init__(
        self, link_repository: ILinkRepository, chat_repository: IChatRepository
    ) -> None:
        self._link_repository = link_repository
        self._chat_repository = chat_repository

    async def execute(self, link_delete_dto: LinkToDeleteDTO) -> AbstractLink:
        """Выполняет use_case.

        Args:
            link_delete_dto (LinkToDeleteDTO): информация о ссылке для удаления

        Returns:
            AbstractLink: информация об удаленной ссылке

        Raises:
            NotFoundError: при попытке удалить несуществующую ссылку или ссылку для
                чата, который не существует
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        if not await self._chat_repository.is_exists(chat_id=link_delete_dto.chat_id):
            msg = f"Чат с id {link_delete_dto.chat_id} не существует"
            raise NotFoundError(msg=msg)

        try:
            link = await self._link_repository.untrack(link_delete_dto)
            logger.info(
                "Ссылка успешно удалена из отслеживания", link=link_delete_dto.url
            )
        except LinkDoesNotExistError:
            msg = f"Ссылка {link_delete_dto.url} не отслеживается"
            raise NotFoundError(msg=msg) from None

        return link
