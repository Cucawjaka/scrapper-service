from datetime import datetime
from typing import ClassVar

from application.dto.link import LinkDTO, LinkPollStateDTO, LinkToDeleteDTO
from application.dto.notification import LinkPollResultDTO
from domain.links.abstract import AbstractLink
from errors.application import LinkDoesNotExistError, LinkIsAlreadyTrackedError
from infrastructure.repositories.in_memory_storage import (
    chat_and_link_to_tags,
    chat_to_links,
    link_to_chats,
    links,
    poll_state,
)


class LinkInMemoryRepository:
    """In-memory репозиторий для работы со ссылками."""

    _links: ClassVar[dict[str, AbstractLink]] = links
    _chat_to_links: ClassVar[dict[int, set[str]]] = chat_to_links
    _link_to_chats: ClassVar[dict[str, set[int]]] = link_to_chats
    _poll_state: ClassVar[dict[str, LinkPollStateDTO]] = poll_state
    _chat_and_link_to_tags: dict[tuple[int, str], set[str]] = chat_and_link_to_tags

    async def add(self, link: LinkDTO, current_time: datetime | None = None) -> None:
        """Сохраняет ссылку.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            link (LinkDTO): ссылка для сохранения
            current_time (datetime | None): текущее время для установки

        Raises:
            LinkIsAlreadyTrackedError: при попытке повторного отслеживания ссылки

        """
        if link.link.url not in self._links:
            self._links[link.link.url] = link.link

        if link.chat_id not in self._chat_to_links:
            self._chat_to_links[link.chat_id] = set()

        if link.link.url not in self._link_to_chats:
            self._link_to_chats[link.link.url] = set()

        if link.link.url in self._chat_to_links[link.chat_id]:
            msg = f"Ссылка {link.link.url} уже отслеживается для чата {link.chat_id}"
            raise LinkIsAlreadyTrackedError(msg=msg)

        self._poll_state[link.link.url] = LinkPollStateDTO.default_poll_state(
            current_time=current_time
        )
        self._chat_and_link_to_tags[(link.chat_id, link.link.url)] = set(link.tags)
        self._chat_to_links[link.chat_id].add(link.link.url)
        self._link_to_chats[link.link.url].add(link.chat_id)

    async def get_all_by_chat_id(self, chat_id: int) -> list[LinkDTO]:
        """Получает все отслеживаемые ссылки для чата.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            list[LinkDTO]: список отслеживаемых ссылок

        """
        urls = self._chat_to_links.get(chat_id, set())
        return [
            LinkDTO(
                link=self._links[url],
                tags=list(self._chat_and_link_to_tags.get((chat_id, url), [])),
                chat_id=chat_id,
            )
            for url in urls
        ]

    async def untrack(self, link: LinkToDeleteDTO) -> LinkDTO:
        """Удаляет связь ссылки с конкретным чатом.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            link (LinkToDeleteDTO): DTO с информацией об удаляемой ссылке

        Returns:
            LinkDTO: информация об удаленной ссылке

        Raises:
            LinkDoesNotExistError: при попытке удаления несуществующей ссылки

        """
        if (
            link.chat_id not in self._chat_to_links
            or link.url not in self._chat_to_links[link.chat_id]
        ):
            msg = f"Ссылка {link.url} не отслеживается для чата {link.chat_id}"
            raise LinkDoesNotExistError(msg=msg)

        self._link_to_chats[link.url].remove(link.chat_id)
        self._chat_to_links[link.chat_id].remove(link.url)
        tags = self._chat_and_link_to_tags.pop((link.chat_id, link.url), None)

        if not self._link_to_chats[link.url]:
            self._link_to_chats.pop(link.url, None)
            self._poll_state.pop(link.url, None)
            return LinkDTO(
                link=self._links.pop(link.url),
                tags=list(tags) if tags is not None else [],
                chat_id=link.chat_id,
            )
        return LinkDTO(
            link=self._links[link.url],
            tags=list(tags) if tags is not None else [],
            chat_id=link.chat_id,
        )

    async def delete(self, link: AbstractLink) -> None:
        """Удаляет ссылку из отслеживания для всех чатов.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            link (AbstractLink): ссылка для удаления

        Raises:
            LinkDoesNotExistError: при попытке удаления несуществующей ссылки

        """
        if link.url not in self._links:
            msg = f"Ссылка {link.url} не отслеживается"
            raise LinkDoesNotExistError(msg=msg)

        chat_ids = self._link_to_chats.pop(link.url, set())
        for chat_id in chat_ids:
            self._chat_and_link_to_tags.pop((chat_id, link.url), None)
            self._chat_to_links[chat_id].remove(link.url)
        self._poll_state.pop(link.url, None)
        self._links.pop(link.url, None)

    async def update_poll_states(
        self, links: list[LinkPollResultDTO], current_time: datetime
    ) -> list[LinkPollResultDTO]:
        """Обновляет информацию о последнем опросе ссылкок.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            links (list[LinkPollResultDTO]): массив DTO с информацией о ссылке и времени
            последнего опроса
            current_time (datetime): текущее время для сравнения

        Returns:
            list[LinkPollResultDTO]: список ссылок, по которым было получено обновление

        """
        links_to_nitify: list[LinkPollResultDTO] = []

        for link in links:
            previous_poll_state = self._poll_state.get(link.link.url)
            if previous_poll_state is None:
                continue

            self._poll_state[link.link.url] = LinkPollStateDTO.next_state(
                current_time, previous_poll_state, link.last_updated_at
            )

        return links_to_nitify

    async def update_faiiled_poll_states(
        self, errors: dict[str, BaseException], current_time: datetime
    ) -> None:
        """Обновляет информацию о последнем опросе ссылкок, по которым произошла ошибка.

        Метод асинхронный для соответствия интерфейту ILinkRepository

        Args:
            errors (dict[str, BaseException]): словарь с URL ссылок и возникшими
                ошибками
            current_time (datetime): текущее время для сравнения

        """
        for url in errors:
            previous_poll_state = self._poll_state.get(url)
            if previous_poll_state is None:
                continue

            self._poll_state[url] = LinkPollStateDTO.next_state(
                current_time=current_time,
                previous_state=previous_poll_state,
                last_updated_at=previous_poll_state.last_updated_at,
            )

    async def get_links_to_poll(
        self, current_time: datetime, batch_size: int
    ) -> list[AbstractLink]:
        """Получает список ссылок, которые необходимо опросить.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            current_time (datetime): текущее время для сравнения с next_check_at
            batch_size (int): количество ссылок для получения за один запрос

        Returns:
            list[AbstractLink]: список ссылок, которые необходимо опросить

        """
        links_to_poll: list[AbstractLink] = []
        for url, state in self._poll_state.items():
            if state.next_poll_at <= current_time:
                links_to_poll.append(self._links[url])
            if len(links_to_poll) >= batch_size:
                break
        return links_to_poll
