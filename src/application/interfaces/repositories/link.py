from datetime import datetime
from typing import Protocol

from application.dto.link import (
    LinkDTO,
    LinkPollStateDTO,
    LinkToDeleteDTO,
    TrackedLinksCountDTO,
)
from domain.links.abstract import AbstractLink


class ILinkRepository(Protocol):
    """Интерфейс репозитория для работы со ссылками."""

    async def add(self, link: LinkDTO, poll_state: LinkPollStateDTO) -> None:
        """Сохраняет ссылку.

        Необходимо вызывать метод внутри UoW.

        Args:
            link (LinkDTO): ссылка для сохранения
            poll_state: LinkPollStateDTO: состояние опроса ссылки

        Raises:
            LinkIsAlreadyTrackedError: при попытке повторного отслеживания ссылки
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def get_all_by_chat_id(self, chat_id: int) -> list[LinkDTO]:
        """Получает все отслеживаемые ссылки для чата.

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            list[LinkDTO]: список отслеживаемых ссылок

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def untrack(self, link: LinkToDeleteDTO) -> LinkDTO:
        """Удаляет связь ссылки с конкретным чатом.

        Args:
            link (LinkToDeleteDTO): DTO с информацией об удаляемой ссылке

        Returns:
            LinkDTO: информация об удаленной ссылке

        Raises:
            LinkDoesNotExistError: при попытке удаления несуществующей ссылки
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def update_poll_states(self, links: list[LinkPollStateDTO]) -> None:
        """Обновляет информацию о последнем опросе ссылкок.

        Args:
            links (list[LinkPollResultDTO]): массив DTO с информацией о ссылке и времени
            последнего опроса

        Returns:
            list[LinkPollResultDTO]: список ссылок, по которым было получено обновление

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def get_links_to_poll(
        self, current_time: datetime, batch_size: int
    ) -> dict[AbstractLink, LinkPollStateDTO]:
        """Получает список ссылок, которые необходимо опросить.

        Необходимо вызывать метод внутри UoW.

        Args:
            current_time (datetime): текущее время
            batch_size (int): количество ссылок для получения за один запрос

        Returns:
            list[LinkPollStateDTO]: список ссылок, которые необходимо опросить

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def get_tracked_links_count(self) -> TrackedLinksCountDTO:
        """Получает количество отслеживаемых ссылок по доменам.

        Returns
            TrackedLinksCountDTO: DTO для представления информации о количестве ссылок

        Raises
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...
