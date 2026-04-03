from typing import Protocol, TypeVar

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import PollingRequestDTO
from domain.links.abstract import AbstractLink

TLink = TypeVar("TLink", bound=AbstractLink)


class IPoller(Protocol[TLink]):
    """Интерфейс для проверки состояния ссылок."""

    async def poll_many(
        self, links: list[PollingRequestDTO[TLink]]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, Exception]]:
        """Возвращает уведомления, связанные с несколькими ссылками.

        Args:
            links (list[PollingRequestDTO[TLink]]): список запросов на опрос
                Stackoverflow-ссылок.

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, Exception]]: кортеж
                из списка уведомлений и словаря ошибок

        """
        ...
