from datetime import datetime
from typing import Protocol

from application.dto.poll import StackoverflowAPIContentDTO, StackoverflowCheckUpdateDTO
from domain.links.stackoverflow import StackoverflowLink


class IStackoverflowClient(Protocol):
    """Клиент для работы с сайтом stackoverflow.com."""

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
        ...

    async def get_comments(
        self,
        link: StackoverflowLink,
        fromdate: datetime,
        todate: datetime,
        filter_: str = "!SyjNqbwGU2NWZ260WW",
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
        ...

    async def get_answers(
        self,
        link: StackoverflowLink,
        fromdate: datetime,
        todate: datetime,
        filter_: str = "!SyjNqbwGU2NWZ2A*pD",
    ) -> tuple[StackoverflowAPIContentDTO, ...]:
        """Возвращает все ответы, связанные с ссылкой.

        Args:
            link (StackoverflowLink): класс представляющий ссылку
            fromdate (datetime): дата начала периода
            todate (datetime): дата окончания периода
            filter_ (str): фильтр для запроса

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        Returns:
            tuple[StackoverflowAPIContentDTO, ...]: кортеж с событиями

        """
        ...
