from datetime import UTC, datetime
from typing import Any

import httpx
import structlog

from application.dto.poll import (
    StackoverflowAPIContentDTO,
    StackoverflowCheckUpdateDTO,
    StackoverflowEventType,
)
from domain.links.stackoverflow import StackoverflowLink
from errors.application import IntegrationError, LinkIsNotSupportedError
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient
from infrastructure.metrics.metrics import observe_request_duration

logger = structlog.get_logger()

FROMDATE_PARAM_NAME = "fromdate"
TODATE_PARAM_NAME = "todate"

LAST_UPDATED_FIELD_NAME = "last_activity_date"
ITEMS_FIELD_NAME = "items"


class StackoverflowAPIClient:
    """Клиент для работы с сайтом stackoverflow.com."""

    def __init__(self, client: ProtectedHTTPClient) -> None:
        self._client = client

    def _raise_for_status(  # noqa: C901, PLR0912
        self, response: httpx.Response
    ) -> None:
        match response.status_code:
            case 200:
                return
            case 400:
                msg = "Bad parameter"
                raise IntegrationError(msg)
            case 401:
                msg = "Access token required"
                raise IntegrationError(msg)
            case 402:
                msg = "Invalid access token"
                raise IntegrationError(msg)
            case 403:
                msg = "Access denied"
                raise IntegrationError(msg)
            case 404:
                msg = "No method"
                raise IntegrationError(msg)
            case 405:
                msg = "Key required"
                raise IntegrationError(msg)
            case 406:
                msg = "Access token compromised"
                raise IntegrationError(msg)
            case 407:
                msg = "Write failed"
                raise IntegrationError(msg)
            case 409:
                msg = "Duplicate request"
                raise IntegrationError(msg)
            case 500:
                msg = "Internal error"
                raise IntegrationError(msg)
            case 502:
                msg = "Throttle Error"
                raise IntegrationError(msg)
            case 503:
                msg = "Temporarily unavailable"
                raise IntegrationError(msg)
            case _:
                msg = f"Непредвиденный статус код {response.status_code}"
                raise IntegrationError(msg)

    @observe_request_duration(scope="external_source", scope_type="stackoverflow.com")
    async def get(self, link: StackoverflowLink) -> StackoverflowCheckUpdateDTO:
        """Возвращает информацию о последнем обновлении вопроса StackOverflow.

        Args:
            link (StackoverflowLink): класс представляющий ссылку

        Returns:
            LinkPollResultDTO: DTO ответа апи

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        try:
            response = await self._client.send_request(
                method="GET", path=link.get_api_path()
            )
        except RetryableHTTPError as e:
            msg = "Превышено количество попыток запросов к API stackoverflow.com"
            raise IntegrationError(msg) from e

        self._raise_for_status(response)

        data: dict[str, Any] = response.json()

        items = data.get(ITEMS_FIELD_NAME)

        if not isinstance(items, list) or not items:
            msg = f"Ссылка {link.url} не поддерживается"
            raise LinkIsNotSupportedError(msg)

        first_item = items[0]
        if LAST_UPDATED_FIELD_NAME not in first_item:
            msg = f"Ссылка {link.url} не поддерживается"
            raise LinkIsNotSupportedError(msg)

        return StackoverflowCheckUpdateDTO(
            link=link,
            title=first_item.get("title", ""),
            last_updated_at=datetime.fromtimestamp(
                first_item[LAST_UPDATED_FIELD_NAME], UTC
            ),
        )

    @observe_request_duration(scope="external_source", scope_type="stackoverflow.com")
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
            tuple[StackoverflowAPIContentDTO, ...]: кортеж с событиями

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        try:
            response = await self._client.send_request(
                method="GET",
                path=link.get_comments_api_path(),
                params={
                    FROMDATE_PARAM_NAME: int(fromdate.timestamp()),
                    TODATE_PARAM_NAME: int(todate.timestamp()),
                    "filter": filter_,
                },
            )
        except RetryableHTTPError as e:
            msg = "Превышено количество попыток запросов к API stackoverflow.com"
            raise IntegrationError(msg) from e

        self._raise_for_status(response)

        data: dict[str, Any] = response.json()

        events: list[StackoverflowAPIContentDTO] = []
        for item in data.get(ITEMS_FIELD_NAME, []):
            event = StackoverflowAPIContentDTO(
                type=StackoverflowEventType.COMMENT,
                username=item["owner"]["display_name"],
                created_at=datetime.fromtimestamp(item["creation_date"], UTC),
                preview=(item.get("body") or "")[:200],
            )
            events.append(event)
        return tuple(events)

    @observe_request_duration(scope="external_source", scope_type="stackoverflow.com")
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
        try:
            response = await self._client.send_request(
                method="GET",
                path=link.get_answers_api_path(),
                params={
                    FROMDATE_PARAM_NAME: int(fromdate.timestamp()),
                    TODATE_PARAM_NAME: int(todate.timestamp()),
                    "filter": filter_,
                },
            )
        except RetryableHTTPError as e:
            msg = "Превышено количество попыток запросов к API stackoverflow.com"
            raise IntegrationError(msg) from e

        self._raise_for_status(response)

        data: dict[str, Any] = response.json()

        events: list[StackoverflowAPIContentDTO] = []
        for item in data.get(ITEMS_FIELD_NAME, []):
            event = StackoverflowAPIContentDTO(
                type=StackoverflowEventType.ANSWER,
                username=item["owner"]["display_name"],
                created_at=datetime.fromtimestamp(item["creation_date"], UTC),
                preview=item["body"][:200],
            )
            events.append(event)
        return tuple(events)
