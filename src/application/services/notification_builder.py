import structlog

from application.dto.notification import LinkNotifyDTO, LinkPollResultDTO
from application.interfaces.repositories.chat import IChatRepository
from application.services.formatter import FormatterService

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
        url_to_link_poll_result_dto = {link.link.url: link for link in links}
        link_to_chat_ids: dict[str, list[int]] = (
            await self._chat_repository.get_all_by_links(
                link_urls=url_to_link_poll_result_dto.keys()
            )
        )

        return [
            LinkNotifyDTO(
                link_id=str(url_to_link_poll_result_dto[link].link.id),
                url=link,
                tg_chat_ids=tg_chat_ids,
                description=self._formatter_service.format(
                    url_to_link_poll_result_dto[link]
                ),
            )
            for link, tg_chat_ids in link_to_chat_ids.items()
        ]
