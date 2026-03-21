from datetime import datetime, timedelta

from asyncpg import UniqueViolationError
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto.link import LinkDTO, LinkPollStateDTO, LinkToDeleteDTO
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


class LinkORMRepository:
    """Репозиторий для работы со ссылками и подписками."""

    def __init__(
        self, session: AsyncSession, link_factory: LinkFactory, lease_time: timedelta
    ) -> None:
        self._session = session
        self._link_factory = link_factory
        self._lease_time = lease_time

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
            stmt = select(LinkModel).where(LinkModel.url == link.link.url)
            result = await self._session.execute(stmt)
            link_model = result.scalar_one_or_none()

            if link_model is None:
                link_model = LinkModel(
                    id=link.link.id,
                    url=link.link.url,
                    next_poll_at=poll_state.next_poll_at,
                )
                self._session.add(link_model)
                await self._session.flush()

            try:
                subscription_model = SubscriptionModel(
                    chat_id=link.chat_id,
                    link_url=link.link.url,
                    link=link_model,
                )
                self._session.add(subscription_model)
                await self._session.flush()
            except IntegrityError as e:
                if isinstance(e.orig, UniqueViolationError):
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

            count_stmt = (
                select(func.count())
                .select_from(SubscriptionModel)
                .where(SubscriptionModel.link_url == link.url)
            )
            count_result = await self._session.execute(count_stmt)
            subscriptions_count = count_result.scalar_one()

            if subscriptions_count == 0:
                delete_stmt = delete(LinkModel).where(LinkModel.url == link.url)
                await self._session.execute(delete_stmt)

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
