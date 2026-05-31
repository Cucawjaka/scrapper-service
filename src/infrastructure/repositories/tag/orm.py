from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from errors.application import IntegrationError
from infrastructure.db.models.subscriptions import SubscriptionModel
from infrastructure.db.models.tags import TagModel
from infrastructure.metrics.metrics import observe_request_duration


class TagORMRepository:
    """Репозиторий для работы с тегами."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @observe_request_duration(scope="database", scope_type="tags.add_many")
    async def add_many(self, tags: list[str]) -> None:
        """Сохраняет теги в бд.

        Метод должен вызываться из UoW.

        Args:
            tags (list[str]): список тегов для сохранения

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        unique_tags = set(tags)
        if not unique_tags:
            return

        try:
            stmt = (
                insert(TagModel)
                .values([{"name": tag_name} for tag_name in unique_tags])
                .on_conflict_do_nothing(index_elements=[TagModel.name])
            )

            await self._session.execute(stmt)
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(
        scope="database", scope_type="tags.get_by_chat_id_and_link_url"
    )
    async def get_by_chat_id_and_link_url(
        self,
        chat_id: int,
        link_url: str,
    ) -> list[str]:
        """Возвращает список тегов для подписки по chat_id и link_url."""
        try:
            stmt = select(SubscriptionModel).where(
                SubscriptionModel.chat_id == chat_id,
                SubscriptionModel.link_url == link_url,
            )
            result = await self._session.execute(stmt)
            subscription = result.scalar_one_or_none()

            if subscription is None:
                return []

            return [tag.name for tag in subscription.tags]
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="tags.delete")
    async def delete(self, tag: str) -> None:
        """Удаляет тег.

        Args:
            tag (str): тег для удаления

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            await self._session.execute(delete(TagModel).where(TagModel.name == tag))
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(scope="database", scope_type="tags.update")
    async def update(self, old_tag: str, new_tag: str) -> None:
        """Обновляет тег.

        Args:
            old_tag (str): старыое название тега
            new_tag (str): новое название тега

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            stmt = update(TagModel).where(TagModel.name == old_tag).values(name=new_tag)

            await self._session.execute(stmt)

        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
