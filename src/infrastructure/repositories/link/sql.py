from datetime import datetime, timedelta

import asyncpg

from application.dto.link import (
    LinkDTO,
    LinkPollStateDTO,
    LinkToDeleteDTO,
    TrackedLinksCountDTO,
)
from application.factories.link import LinkFactory
from domain.links.abstract import AbstractLink
from errors.application import (
    IntegrationError,
    LinkDoesNotExistError,
    LinkIsAlreadyTrackedError,
)
from infrastructure.metrics.metrics import observe_request_duration


class LinkSQLRepository:
    """Репозиторий для работы со ссылками и подписками."""

    def __init__(
        self,
        connection: asyncpg.Connection,
        link_factory: LinkFactory,
        lease_time: timedelta,
    ) -> None:
        self._connection = connection
        self._link_factory = link_factory
        self._lease_time = lease_time

    @observe_request_duration(scope="database", scope_type="links.add")
    async def add(self, link: LinkDTO, poll_state: LinkPollStateDTO) -> None:
        """Сохраняет ссылку.

        Args:
            link (LinkDTO): ссылка для сохранения
            poll_state: LinkPollStateDTO: состояние опроса ссылки

        Raises:
            LinkIsAlreadyTrackedError: при попытке повторного отслеживания ссылки
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            row: asyncpg.Record | None = await self._connection.fetchrow(
                "SELECT * FROM links WHERE url = $1 FOR UPDATE", link.link.url
            )
            if row is None:
                await self._connection.execute(
                    """
                        INSERT INTO links(id, url, next_poll_at, polls_without_update,
                            processing_lease_until)
                        VALUES ($1, $2, $3, $4, $5)
                        ON CONFLICT DO NOTHING
                    """,
                    link.link.id,
                    link.link.url,
                    poll_state.next_poll_at,
                    0,
                    None,
                )

            try:
                subscription_id: int | None = await self._connection.fetchval(
                    """
                        INSERT INTO subscriptions(chat_id, link_url)
                        VALUES ($1, $2)
                        RETURNING id
                    """,
                    link.chat_id,
                    link.link.url,
                )
            except asyncpg.UniqueViolationError as e:
                msg = (
                    f"Ссылка {link.link.url} уже отслеживается для "
                    f"чата {link.chat_id}"
                )
                raise LinkIsAlreadyTrackedError(msg=msg) from e

            if subscription_id is None:
                msg = f"Ошибка при сохранении подписки для ссылки {link.link.url}"
                raise IntegrationError(msg=msg)

            await self._connection.executemany(
                """
                    INSERT INTO link_tags(tag_name, subscription_id)
                    VALUES ($1, $2)
                """,
                [(tag_name, subscription_id) for tag_name in set(link.tags)],
            )
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="links.get_all_by_chat_id")
    async def get_all_by_chat_id(self, chat_id: int) -> list[LinkDTO]:
        """Получает все отслеживаемые ссылки для чата.

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            list[LinkDTO]: список отслеживаемых ссылок

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            rows: list[asyncpg.Record] = await self._connection.fetch(
                """
                    SELECT
                        l.id AS link_id,
                        s.link_url AS link_url,
                        l_t.tag_name as tag_name
                    FROM subscriptions s
                    JOIN links l
                        ON l.url = s.link_url
                    LEFT JOIN link_tags l_t
                        ON l_t.subscription_id = s.id
                    WHERE s.chat_id = $1
                """,
                chat_id,
            )

            links: dict[str, LinkDTO] = {}
            for row in rows:
                link_url = row["link_url"]
                tag_name = row["tag_name"]

                if link_url not in links:
                    link_dto = LinkDTO(
                        link=self._link_factory.create(
                            id_=row["link_id"], str_link=link_url
                        ),
                        chat_id=chat_id,
                        tags=[tag_name] if tag_name is not None else [],
                    )

                    links[link_url] = link_dto
                elif tag_name is not None:
                    links[link_url].tags.append(tag_name)

            return list(links.values())

        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="links.untrack")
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
        try:
            subscription_rows: list[asyncpg.Record] = await self._connection.fetch(
                """
                    SELECT
                        s.id AS id,
                        l.id AS link_id,
                        s.link_url AS link_url,
                        l_t.tag_name as tag_name
                    FROM subscriptions s
                    JOIN links l
                        ON l.url = s.link_url
                    LEFT JOIN link_tags l_t
                        ON l_t.subscription_id = s.id
                    WHERE link_url = $1
                    AND chat_id = $2
                    """,
                link.url,
                link.chat_id,
            )
            if not subscription_rows:
                msg = f"Ссылка {link.url} не отслеживается для чата {link.chat_id}"
                raise LinkDoesNotExistError(msg=msg)

            await self._connection.execute(
                "DELETE FROM subscriptions WHERE id = $1",
                subscription_rows[0]["id"],
            )

            tags: set[str] = set()
            for row in subscription_rows:
                if row["tag_name"] is not None:
                    tags.add(row["tag_name"])

            return LinkDTO(
                link=self._link_factory.create(
                    id_=subscription_rows[0]["link_id"],
                    str_link=subscription_rows[0]["link_url"],
                ),
                chat_id=link.chat_id,
                tags=list(tags),
            )

        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="links.update_poll_states")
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
        if not links:
            return

        params: list[object] = []
        values_parts: list[str] = []

        for i, link in enumerate(links):
            row = (
                link.link.id,
                link.last_updated_at,
                link.last_polled_at,
                link.next_poll_at,
                link.polls_without_update,
                None,
            )
            base = i * 6
            values_parts.append(
                f"(${base+1}::uuid, ${base+2}::timestamptz, ${base+3}::timestamptz, "
                f"${base+4}::timestamptz, ${base+5}::int, ${base+6}::timestamptz)"
            )
            params.extend(row)

        values_sql = ", ".join(values_parts)

        try:
            await self._connection.execute(
                f"""
                    UPDATE links
                    SET
                        last_updated_at = v.last_updated_at,
                        last_polled_at = v.last_polled_at,
                        next_poll_at = v.next_poll_at,
                        polls_without_update = v.polls_without_update,
                        processing_lease_until = v.processing_lease_until
                    FROM (
                        VALUES {values_sql}
                    )
                        AS v(
                            id,
                            last_updated_at,
                            last_polled_at,
                            next_poll_at,
                            polls_without_update,
                            processing_lease_until
                        )
                    WHERE links.id = v.id
                """,
                *params,
            )

        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="links.get_links_to_poll")
    async def get_links_to_poll(
        self, current_time: datetime, batch_size: int
    ) -> dict[AbstractLink, LinkPollStateDTO]:
        """Получает список ссылок, которые необходимо опросить.

        Args:
            current_time (datetime): текущее время
            batch_size (int): количество ссылок для получения за один запрос

        Returns:
            list[LinkPollStateDTO]: список ссылок, которые необходимо опросить

        """
        try:
            rows: list[asyncpg.Record] = await self._connection.fetch(
                """
                    WITH claimed AS (
                        SELECT id FROM links
                        WHERE next_poll_at <= $1
                        AND (
                            processing_lease_until IS NULL
                            OR processing_lease_until <= $1
                        )
                        ORDER BY next_poll_at, id
                        LIMIT $2
                        FOR UPDATE SKIP LOCKED
                    )
                    UPDATE links
                    SET processing_lease_until = $1 + $3
                    FROM claimed
                    WHERE links.id = claimed.id
                    RETURNING
                        links.id,
                        links.url,
                        links.next_poll_at,
                        links.last_updated_at,
                        links.last_polled_at,
                        links.polls_without_update
                """,
                current_time,
                batch_size,
                self._lease_time,
            )

            links_to_poll: dict[AbstractLink, LinkPollStateDTO] = {}
            for row in rows:
                link = self._link_factory.create(id_=row["id"], str_link=row["url"])
                links_to_poll[link] = LinkPollStateDTO(
                    link=link,
                    last_updated_at=row["last_updated_at"],
                    last_polled_at=row["last_polled_at"],
                    next_poll_at=row["next_poll_at"],
                    polls_without_update=row["polls_without_update"],
                )

        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
        else:
            return links_to_poll

    async def get_tracked_links_count(self) -> TrackedLinksCountDTO:
        """Получает количество отслеживаемых ссылок по доменам.

        Returns
            TrackedLinksCountDTO: DTO для представления информации о количестве ссылок

        Raises
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            row: asyncpg.Record | None = await self._connection.fetchrow(
                r"""
                    SELECT
                        COUNT(*) FILTER (WHERE url ILIKE '%github.com%') AS github,
                        COUNT(*) FILTER (
                            WHERE url ILIKE '%stackoverflow%'
                        ) AS stackoverflow
                """
            )
            if row is None:
                msg = "Ошибка при работе с базой данныx"
                raise IntegrationError(msg=msg)

            return TrackedLinksCountDTO(
                github=row["github"], stackoverflow=row["stackoverflow"]
            )
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
