from datetime import UTC, datetime

from application.dto.poll import StackoverflowAPIContentDTO, StackoverflowCheckUpdateDTO
from domain.links.stackoverflow import StackoverflowLink


class StackoverflowNoopClient:
    """Клиент для работы с сайтом stackoverflow.com не выполняющий операций."""

    async def get(self, link: StackoverflowLink) -> StackoverflowCheckUpdateDTO:
        """Возвращает время уведомления, связанное с ссылкой..

        Args:
            link (StackoverflowLink): класс представляющий ссылку

        Returns:
            StackoverflowCheckUpdateDTO: DTO с информацией о последнем обновлении ссылки

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        return StackoverflowCheckUpdateDTO(
            link=link,
            title="noop",
            last_updated_at=datetime(1970, 1, 1, tzinfo=UTC),
        )

    async def get_comments(
        self,
        link: StackoverflowLink,  # noqa: ARG002
        fromdate: datetime,  # noqa: ARG002
        todate: datetime,  # noqa: ARG002
        filter_: str = "!SyjNqbwGU2NWZ260WW",  # noqa: ARG002
    ) -> tuple[StackoverflowAPIContentDTO, ...]:
        """Возвращает все комментарии, связанные с ссылкой.

        Args:
            link (StackoverflowLink): класс представляющий ссылку
            fromdate (datetime): дата начала периода
            todate (datetime): дата окончания периода
            filter_ (str): фильтр для запроса

        Returns:
            tuple[GithubAPIContentDTO, ...]: кортеж с событиями

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        return ()

    async def get_answers(
        self,
        link: StackoverflowLink,  # noqa: ARG002
        fromdate: datetime,  # noqa: ARG002
        todate: datetime,  # noqa: ARG002
        filter_: str = "!SyjNqbwGU2NWZ2A*pD",  # noqa: ARG002
    ) -> tuple[StackoverflowAPIContentDTO, ...]:
        """Возвращает все ответы, связанные с ссылкой.

        Args:
            link (StackoverflowLink): класс представляющий ссылку
            fromdate (datetime): дата начала периода
            todate (datetime): дата окончания периода
            filter_ (str): фильтр для запроса

        Returns:
            tuple[GithubAPIContentDTO, ...]: кортеж с событиями

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        return ()
