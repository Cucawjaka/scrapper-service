import dataclasses
from collections import defaultdict

import structlog

from application.dto.notification import LinkNotifyDTO, LinkPollResultDTO
from application.dto.poll import EventDTO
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

    def _group_events_by_author(
        self, link_dto: LinkPollResultDTO
    ) -> dict[str, list[EventDTO]]:
        events_by_author: dict[str, list[EventDTO]] = defaultdict(list)

        for event in link_dto.events:
            events_by_author[event.username].append(event)

        return dict(events_by_author)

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

        notifications: list[LinkNotifyDTO] = []

        for link_url, tg_chat_ids in link_to_chat_ids.items():
            link_poll_result = url_to_link_poll_result_dto[link_url]

            if not link_poll_result.events:
                notifications.append(
                    LinkNotifyDTO(
                        link_id=str(link_poll_result.link.id),
                        url=link_url,
                        tg_chat_ids=tg_chat_ids,
                        author="",
                        description=self._formatter_service.format(link_poll_result),
                    )
                )
                continue

            events_by_author = self._group_events_by_author(link_poll_result)

            for author, events in events_by_author.items():
                grouped_link_poll_result = dataclasses.replace(
                    link_poll_result, events=tuple(events)
                )

                notifications.append(
                    LinkNotifyDTO(
                        link_id=str(link_poll_result.link.id),
                        url=link_url,
                        tg_chat_ids=tg_chat_ids,
                        author=author,
                        description=self._formatter_service.format(
                            grouped_link_poll_result
                        ),
                    )
                )

        return notifications
