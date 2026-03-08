from datetime import datetime
from typing import Protocol

from application.dto.link import LinkToDeleteDTO, LinkToSaveDTO
from application.dto.notification import LinkPollResultDTO
from domain.links.abstract import AbstractLink


class ILinkRepository(Protocol):
    """Интерфейс репозитория для работы со ссылками."""

    async def add(self, link: LinkToSaveDTO) -> None:
        """Сохраняет ссылку.

        Args:
            link (LinkToSaveDTO): ссылка для сохранения

        Raises:
            LinkIsAlreadyTrackedError: при попытке повторного отслеживания ссылки
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def get_all_by_chat_id(self, chat_id: int) -> list[AbstractLink]:
        """Получает все отслеживаемые ссылки для чата.

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            list[AbstractLink]: список отслеживаемых ссылок

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def untrack(self, link: LinkToDeleteDTO) -> AbstractLink:
        """Удаляет связь ссылки с конкретным чатом.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            link (LinkToDeleteDTO): DTO с информацией об удаляемой ссылке

        Returns:
            AbstractLink: информация об удаленной ссылке

        Raises:
            LinkDoesNotExistError: при попытке удаления несуществующей ссылки

        """
        ...

    async def update_poll_states(
        self, links: list[LinkPollResultDTO], current_time: datetime
    ) -> list[LinkPollResultDTO]:
        """Обновляет информацию о последнем опросе ссылкок.

        Args:
            links (list[LinkPollResultDTO]): массив DTO с информацией о ссылке и времени
            последнего опроса
            current_time (datetime): текущее время для сравнения

        Returns:
            list[LinkPollResultDTO]: список ссылок, по которым было получено обновление

        """
        ...

    async def update_faiiled_poll_states(
        self, errors: dict[str, BaseException], current_time: datetime
    ) -> None:
        """Обновляет информацию о последнем опросе ссылкок, по которым произошла ошибка.

        Args:
            errors (dict[str, BaseException]): словарь с URL ссылок и возникшими
                ошибками
            current_time (datetime): текущее время для сравнения

        """

    async def get_links_to_poll(
        self, current_time: datetime, batch_size: int
    ) -> list[AbstractLink]:
        """Получает список ссылок, которые необходимо опросить.

        Args:
            current_time (datetime): текущее время для сравнения с next_check_at
            batch_size (int): количество ссылок для получения за один запрос

        Returns:
            list[AbstractLink]: список ссылок, которые необходимо опросить

        """
        ...
