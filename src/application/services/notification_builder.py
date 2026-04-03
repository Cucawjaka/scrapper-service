import structlog

from application.dto.notification import LinkNotifyDTO, LinkPollResultDTO
from application.interfaces.repositories.chat import IChatRepository
from application.services.formatter import FormatterService
from errors.application import LinkDoesNotExistError

logger = structlog.get_logger(__name__)


class NotificationBuilderService:
    """Формирует сообщения для отправки в bot service."""

    def __init__(
        self,
        chat_repository: IChatRepository,
        formatter_service: FormatterService,
    ) -> None:
        self._chat_repository = chat_repository
        self._formatter_service = formatter_service

    async def build(self, links: list[LinkPollResultDTO]) -> list[LinkNotifyDTO]:
        """Формирует сообщения для отправки в bot service.

        Args:
            links (list[LinkPollResultDTO]): массив DTO с информацией об обновленной
                ссылке

        Returns:
            list[LinkNotifyDTO]: массив DTO для отправки в bot service

        """
        link_to_chat_ids: dict[LinkPollResultDTO, list[int]] = {}
        for link in links:
            try:
                link_to_chat_ids[link] = await self._chat_repository.get_all_by_link(
                    link.link.url
                )
            except LinkDoesNotExistError as e:
                logger.exception(
                    f"Ошибка при получении чатов для ссылки {link.link.url}",
                    error=str(e),
                )

        return [
            LinkNotifyDTO(
                link_id=str(link.link.id),
                url=link.link.url,
                tg_chat_ids=tg_chat_ids,
                description=self._formatter_service.format(link),
            )
            for link, tg_chat_ids in link_to_chat_ids.items()
        ]
