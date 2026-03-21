import structlog

from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.uow import IUnitOfWork

logger = structlog.getLogger(__name__)


class ChatDeleteUseCase:
    """Use case для удаления чата."""

    def __init__(self, chat_repository: IChatRepository, uow: IUnitOfWork) -> None:
        self._chat_repository = chat_repository
        self._uow = uow

    async def execute(self, chat_id: int) -> None:
        """Удалить чат.

        Args:
            chat_id (int): id чата в телеграм.

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами
            ChatDoesNotExistError: при попытке получения ссылков для
                несуществующего чата

        """
        async with self._uow:
            await self._chat_repository.delete(chat_id)
        logger.info("Чат успешно удален", chat_id=chat_id)
