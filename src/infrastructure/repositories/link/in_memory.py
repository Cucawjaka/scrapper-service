from datetime import datetime
from typing import ClassVar

from application.dto.link import (
    LinkDTO,
    LinkPollStateDTO,
    LinkToDeleteDTO,
    TrackedLinksCountDTO,
)
from domain.links.abstract import AbstractLink
from errors.application import LinkDoesNotExistError, LinkIsAlreadyTrackedError
from infrastructure.repositories.in_memory_storage import (
    chat_and_link_to_tags,
    chat_to_links,
    link_to_chats,
    links,
    poll_state,
    registered_tags,
)


class LinkInMemoryRepository:
    """In-memory репозиторий для работы со ссылками."""

    _links: ClassVar[dict[str, AbstractLink]] = links
    _chat_to_links: ClassVar[dict[int, set[str]]] = chat_to_links
    _link_to_chats: ClassVar[dict[str, set[int]]] = link_to_chats
    _poll_state: ClassVar[dict[str, LinkPollStateDTO]] = poll_state
    _chat_and_link_to_tags: dict[tuple[int, str], set[str]] = chat_and_link_to_tags
    _registered_tags: ClassVar[set[str]] = registered_tags

    async def add(self, link: LinkDTO, poll_state: LinkPollStateDTO) -> None:
        """Сохраняет ссылку.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            link (LinkDTO): ссылка для сохранения
            poll_state (LinkPollStateDTO): состояние опроса ссылки

        Raises:
            LinkIsAlreadyTrackedError: при попытке повторного отслеживания ссылки

        """
        if link.chat_id not in self._chat_to_links:
            self._chat_to_links[link.chat_id] = set()

        if link.link.url in self._chat_to_links[link.chat_id]:
            msg = f"Ссылка {link.link.url} уже отслеживается для чата {link.chat_id}"
            raise LinkIsAlreadyTrackedError(msg=msg)

        if link.link.url not in self._links:
            self._links[link.link.url] = link.link
            self._poll_state[link.link.url] = poll_state
        elif link.link.url not in self._poll_state:
            self._poll_state[link.link.url] = poll_state

        subscription_tags = set(link.tags)
        self._chat_and_link_to_tags[(link.chat_id, link.link.url)] = set(
            subscription_tags
        )
        self._chat_to_links[link.chat_id].add(link.link.url)
        if link.link.url not in self._link_to_chats:
            self._link_to_chats[link.link.url] = set()
        self._link_to_chats[link.link.url].add(link.chat_id)
        self._registered_tags.update(subscription_tags)

    async def get_all_by_chat_id(self, chat_id: int) -> list[LinkDTO]:
        """Получает все отслеживаемые ссылки для чата.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            list[LinkDTO]: список отслеживаемых ссылок

        """
        urls = self._chat_to_links.get(chat_id, set())
        links_to_return: list[LinkDTO] = []

        for url in urls:
            link = self._links.get(url)
            if link is None:
                continue
            links_to_return.append(
                LinkDTO(
                    link=link,
                    tags=list(self._chat_and_link_to_tags.get((chat_id, url), set())),
                    chat_id=chat_id,
                )
            )

        return links_to_return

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

        self._chat_to_links[link.chat_id].discard(link.url)
        self._link_to_chats.get(link.url, set()).discard(link.chat_id)

        tags = set(self._chat_and_link_to_tags.pop((link.chat_id, link.url), set()))

        stored_link = self._links.get(link.url)
        if stored_link is None:
            msg = f"Ссылка {link.url} не отслеживается для чата {link.chat_id}"
            raise LinkDoesNotExistError(msg=msg)

        return LinkDTO(
            link=stored_link,
            tags=list(tags),
            chat_id=link.chat_id,
        )

    async def update_poll_states(self, links: list[LinkPollStateDTO]) -> None:
        """Обновляет информацию о последнем опросе ссылкок.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            links (list[LinkPollStateDTO]): массив DTO с информацией о ссылке и времени
            последнего опроса

        """
        for link in links:
            if link.link.url not in self._poll_state:
                continue
            self._poll_state[link.link.url] = link

    async def get_links_to_poll(
        self, current_time: datetime, batch_size: int
    ) -> dict[AbstractLink, LinkPollStateDTO]:
        """Получает список ссылок, которые необходимо опросить.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Args:
            current_time (datetime): текущее время для сравнения с next_check_at
            batch_size (int): количество ссылок для получения за один запрос

        Returns:
            dict[AbstractLink, LinkPollStateDTO]: список ссылок и состояний для опроса

        """
        links_to_poll: list[tuple[AbstractLink, LinkPollStateDTO]] = []
        for url, state in self._poll_state.items():
            if state.next_poll_at > current_time:
                continue

            link = self._links.get(url)
            if link is None:
                continue

            links_to_poll.append((link, state))

        links_to_poll.sort(key=lambda item: (item[1].next_poll_at, item[0].id))

        return dict(links_to_poll[:batch_size])

    async def get_tracked_links_count(self) -> TrackedLinksCountDTO:
        """Получает количество отслеживаемых ссылок по доменам.

        Метод асинхронный для соответствия интерфейсу ILinkRepository

        Returns
            TrackedLinksCountDTO: DTO для представления информации о количестве ссылок

        Raises
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        github_count = 0
        stackoverflow_count = 0

        for url in self._links:
            if "github" in url:
                github_count += 1
            elif "stackoverflow" in url:
                stackoverflow_count += 1

        return TrackedLinksCountDTO(
            github=github_count, stackoverflow=stackoverflow_count
        )
