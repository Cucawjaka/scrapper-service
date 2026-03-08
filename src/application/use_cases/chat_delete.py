import structlog

from application.interfaces.repositories.chat import IChatRepository

logger = structlog.getLogger(__name__)


class ChatDeleteUseCase:
    """Use case для удаления чата."""

    def __init__(self, chat_repository: IChatRepository) -> None:
        self._chat_repository = chat_repository

    async def execute(self, chat_id: int) -> None:
        """Удалить чат.

        Args:
            chat_id (int): id чата в телеграм.

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами
            ChatDoesNotExistError: при попытке получения ссылков для
                несуществующего чата

        """
        await self._chat_repository.delete(chat_id)
        logger.info("Чат успешно удален", chat_id=chat_id)
