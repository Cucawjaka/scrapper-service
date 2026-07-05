from datetime import datetime, timedelta

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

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
from infrastructure.db.models.link_tags import LinkTagsModel
from infrastructure.db.models.links import LinkModel
from infrastructure.db.models.subscriptions import SubscriptionModel
from infrastructure.metrics.metrics import observe_request_duration


class LinkORMRepository:
    """Репозиторий для работы со ссылками и подписками."""

    def __init__(
        self, session: AsyncSession, link_factory: LinkFactory, lease_time: timedelta
    ) -> None:
        self._session = session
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
            select_stmt = (
                select(LinkModel)
                .where(LinkModel.url == link.link.url)
                .with_for_update()
            )
            result = await self._session.execute(select_stmt)
            link_model = result.scalar_one_or_none()

            if link_model is None:
                insert_stmt = (
                    insert(LinkModel)
                    .values(
                        id=link.link.id,
                        url=link.link.url,
                        next_poll_at=poll_state.next_poll_at,
                    )
                    .on_conflict_do_nothing()
                )
                await self._session.execute(insert_stmt)

            try:
                subscription_model = SubscriptionModel(
                    chat_id=link.chat_id,
                    link_url=link.link.url,
                )
                self._session.add(subscription_model)
                await self._session.flush()
            except IntegrityError as e:
                sqlstate = getattr(e.orig, "sqlstate", None) or getattr(
                    e.orig, "pgcode", None
                )

                if sqlstate == "23505":
                    msg = (
                        f"Ссылка {link.link.url} уже отслеживается для "
                        f"чата {link.chat_id}"
                    )
                    raise LinkIsAlreadyTrackedError(msg=msg) from e

                msg = f"Ошибка при работе с базой данных {e}"
                raise IntegrationError(msg=msg) from e

            unique_tags = set(link.tags)
            if unique_tags:
                self._session.add_all(
                    [
                        LinkTagsModel(
                            tag_name=tag_name, subscription_id=subscription_model.id
                        )
                        for tag_name in unique_tags
                    ]
                )
        except SQLAlchemyError as e:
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
            stmt = select(SubscriptionModel).where(SubscriptionModel.chat_id == chat_id)
            result = await self._session.execute(stmt)
            subscriptions = result.scalars().all()

            return [
                LinkDTO(
                    link=self._link_factory.create(
                        id_=subscription.link.id, str_link=subscription.link.url
                    ),
                    chat_id=chat_id,
                    tags=[tag.name for tag in subscription.tags],
                )
                for subscription in subscriptions
            ]
        except SQLAlchemyError as e:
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
            stmt = select(SubscriptionModel).where(
                SubscriptionModel.link_url == link.url,
                SubscriptionModel.chat_id == link.chat_id,
            )
            result = await self._session.execute(stmt)
            subscription = result.scalar_one_or_none()

            if subscription is None:
                msg = f"Ссылка {link.url} не отслеживается для чата {link.chat_id}"
                raise LinkDoesNotExistError(msg=msg)

            link_model = subscription.link
            tags = subscription.tags

            await self._session.delete(subscription)
            await self._session.flush()

            return LinkDTO(
                link=self._link_factory.create(
                    id_=link_model.id, str_link=link_model.url
                ),
                chat_id=link.chat_id,
                tags=[tag.name for tag in tags],
            )
        except SQLAlchemyError as e:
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

        try:
            await self._session.execute(
                update(LinkModel), [link.to_dict() for link in links]
            )
        except SQLAlchemyError as e:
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
            claimed_cte = (
                select(LinkModel.id)
                .where(LinkModel.next_poll_at <= current_time)
                .where(
                    or_(
                        LinkModel.processing_lease_until.is_(None),
                        LinkModel.processing_lease_until <= current_time,
                    )
                )
                .order_by(LinkModel.next_poll_at, LinkModel.id)
                .limit(batch_size)
                .with_for_update(skip_locked=True)
                .cte("claimed")
            )
            stmt = (
                update(LinkModel)
                .where(LinkModel.id == claimed_cte.c.id)
                .values(processing_lease_until=current_time + self._lease_time)
                .returning(
                    LinkModel.id,
                    LinkModel.url,
                    LinkModel.last_updated_at,
                    LinkModel.last_polled_at,
                    LinkModel.next_poll_at,
                    LinkModel.polls_without_update,
                )
            )
            result = await self._session.execute(stmt)
            link_models = result.mappings().all()

            links_to_poll: dict[AbstractLink, LinkPollStateDTO] = {}
            for link_model in link_models:
                link = self._link_factory.create(
                    id_=link_model["id"], str_link=link_model["url"]
                )
                links_to_poll[link] = LinkPollStateDTO(
                    link=link,
                    last_updated_at=link_model["last_updated_at"],
                    last_polled_at=link_model["last_polled_at"],
                    next_poll_at=link_model["next_poll_at"],
                    polls_without_update=link_model["polls_without_update"],
                )

        except SQLAlchemyError as e:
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
            stmt = select(
                func.count()
                .filter(LinkModel.url.ilike("%github.com%"))
                .label("github"),
                func.count()
                .filter(LinkModel.url.ilike("%stackoverflow%"))
                .label("stackoverflow"),
            )
            result = await self._session.execute(stmt)
            row = result.first()
            if not row:
                msg = "Ошибка при работе с базой данныx"
                raise IntegrationError(msg=msg)

            return TrackedLinksCountDTO(
                github=row.github, stackoverflow=row.stackoverflow
            )
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
