import asyncio
from datetime import UTC, datetime
from typing import Any, cast

import httpx

from application.dto.notification import LinkPollResultDTO
from domain.links.abstract import AbstractLink
from domain.links.stackoverflow import StackoverflowLink
from errors.application import IntegrationError, LinkIsNotSupportedError

STACKOVERFLOW_API_URL = "https://api.stackexchange.com/2.3"

LAST_UPDATED_FIELD_NAME = "last_activity_date"
ITEMS_FIELD_NAME = "items"


class StackoverflowAPIClient:
    """Клиент для работы с сайтом stackoverflow.com."""

    def __init__(self, client: httpx.AsyncClient, semaphore: asyncio.Semaphore) -> None:
        self._client = client
        self._semaphore = semaphore

    async def get(  # noqa: C901, PLR0912, PLR0915
        self, link: StackoverflowLink
    ) -> LinkPollResultDTO:
        """Возвращает все уведомления, связанные с ссылкой.

        Args:
            link (StackoverflowLink): класс представляющий ссылку
            semaphore (asyncio.Semaphore): семафор для ограничения количества
                параллельных запросов

        Returns:
            LinkPollResultDTO: DTO ответа апи

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        async with self._semaphore:
            try:
                response = await self._client.get(link.get_api_path())
            except httpx.RequestError as e:
                msg = f"Ошибка при отправке запроса к API Scrapper service: {e}"
                raise IntegrationError(msg) from e

            data: dict[str, Any] = response.json()
            match response.status_code:
                case 200:
                    items = data.get(ITEMS_FIELD_NAME)

                    if not isinstance(items, list) or not items:
                        msg = f"Ссылка {link.url} не поддерживается"
                        raise LinkIsNotSupportedError(msg)

                    first_item = items[0]
                    if LAST_UPDATED_FIELD_NAME not in first_item:
                        msg = f"Ссылка {link.url} не поддерживается"
                        raise LinkIsNotSupportedError(msg)

                    return LinkPollResultDTO(
                        link=link,
                        last_updated_at=datetime.fromtimestamp(
                            first_item[LAST_UPDATED_FIELD_NAME], UTC
                        ),
                    )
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

    async def get_many(
        self, links: list[StackoverflowLink]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]:
        """Возвращает уведомления, связанные с несколькими ссылками.

        Args:
            links (list[StackoverflowLink]): список ссылок

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        """
        tasks = [self.get(link) for link in links]

        results: list[BaseException | LinkPollResultDTO] = await asyncio.gather(
            *tasks, return_exceptions=True
        )

        errors: dict[AbstractLink, BaseException] = {}

        for i in range(len(results)):
            if isinstance(results[i], BaseException):
                errors[links[i]] = cast(BaseException, results[i])

        return [
            result for result in results if not isinstance(result, BaseException)
        ], errors
