import asyncio
from typing import TYPE_CHECKING, Any, cast

import structlog

from application.dto.notification import LinkNotifyDTO, LinkPollResultDTO
from application.dto.request_context import RequestContextDTO
from application.interfaces.clients.bot import IBotClient
from application.interfaces.repositories.chat import IChatRepository
from errors.application import LinkDoesNotExistError

if TYPE_CHECKING:
    from collections.abc import Coroutine

    from domain.links.abstract import AbstractLink

logger = structlog.get_logger(__name__)


class NotificationService:
    """Отправляет информацию о ссылках с обновлениями в bot service."""

    def __init__(
        self, chat_repository: IChatRepository, bot_client: IBotClient
    ) -> None:
        self._chat_repository = chat_repository
        self._bot_client = bot_client

    async def notify_bot_service(
        self, links: list[LinkPollResultDTO], context: RequestContextDTO
    ) -> dict[str, BaseException]:
        """Отправляет информацию об обновлении ссылки в сервис уведомлений.

        Args:
            links (list[LinkPollResultDTO]): массив DTO с информацией об обновленной
                ссылке
            context (RequestContextDTO): DTO с контекстом запроса

        """
        link_to_chat_ids: dict[AbstractLink, list[int]] = {}
        for link in links:
            try:
                link_to_chat_ids[link.link] = (
                    await self._chat_repository.get_all_by_link(link.link.url)
                )
            except LinkDoesNotExistError as e:
                logger.exception(
                    f"Ошибка при получении чатов для ссылки {link.link.url}",
                    error=str(e),
                )

        tasks: list[Coroutine[Any, Any, None]] = [
            self._bot_client.send_link_update(
                notify_dto=LinkNotifyDTO(
                    link_id=str(link.id),
                    url=link.url,
                    tg_chat_ids=tg_chat_ids,
                ),
                context=context,
            )
            for link, tg_chat_ids in link_to_chat_ids.items()
        ]

        results: list[BaseException | None] = await asyncio.gather(
            *tasks, return_exceptions=True
        )

        errors: dict[str, BaseException] = {}

        for i in range(len(results)):
            if isinstance(results[i], BaseException):
                errors[links[i].link.url] = cast(BaseException, results[i])

        return errors
