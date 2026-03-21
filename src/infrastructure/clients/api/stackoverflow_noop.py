from datetime import UTC, datetime

from application.dto.notification import LinkPollResultDTO
from domain.links.abstract import AbstractLink
from domain.links.stackoverflow import StackoverflowLink


class StackoverflowNoopClient:
    """Клиент для работы с сайтом stackoverflow.com не выполняющий операций."""

    async def get(self, link: StackoverflowLink) -> LinkPollResultDTO:
        """Возвращает все уведомления, связанные с ссылкой."""
        return LinkPollResultDTO(
            link=link,
            last_updated_at=datetime.now(UTC),
        )

    async def get_many(
        self, links: list[StackoverflowLink]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]:
        """Возвращает уведомления, связанные с несколькими ссылками."""
        return [
            LinkPollResultDTO(
                link=link,
                last_updated_at=datetime.now(UTC),
            )
            for link in links
        ], {}
