import structlog

from application.dto.link import LinkDTO
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from errors.application import ChatDoesNotExistError

logger = structlog.getLogger(__name__)


class ListLinksUseCase:
    """Use case для получения списка отслеживаемых ссылок."""

    def __init__(
        self, link_repository: ILinkRepository, chat_repository: IChatRepository
    ) -> None:
        self._link_repository = link_repository
        self._chat_repository = chat_repository

    async def execute(self, chat_id: int) -> list[LinkDTO]:
        """Получить список отслеживаемых ссылок.

        Args:
            chat_id (int): id чата в телеграм.

        Returns:
            list[LinkDTO]: Список отслеживаемых ссылок.

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами
            ChatDoesNotExistError: при попытке получения ссылков для несуществующего
                чата

        """
        if not await self._chat_repository.is_exists(chat_id=chat_id):
            msg = f"Чат с id {chat_id} не существует"
            raise ChatDoesNotExistError(msg=msg)

        links: list[LinkDTO] = await self._link_repository.get_all_by_chat_id(chat_id)
        logger.info("Список ссылок получен", chat_id=chat_id)
        return links
