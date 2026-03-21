import asyncio
from datetime import datetime
from typing import Any, cast

import httpx

from application.dto.notification import LinkPollResultDTO
from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from errors.application import (
    IntegrationError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
)

GITHUB_API_URL = "https://api.github.com/repos"

LAST_UPDATED_FIELD_NAME = "updated_at"


class GitHubAPIClient:
    """Клиент для работы с сайтом github.com."""

    def __init__(self, client: httpx.AsyncClient, semaphore: asyncio.Semaphore) -> None:
        self._client = client
        self._semaphore = semaphore

    async def get(self, link: GitHubLink) -> LinkPollResultDTO:
        """Возвращает время уведомления, связанное с ссылкой.

        Args:
            link (GitHubLink): класс представляющий ссылку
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
                    if LAST_UPDATED_FIELD_NAME not in data:
                        msg = f"Ссылка {link.url} не поддерживается"
                        raise LinkIsNotSupportedError(msg=msg)

                    return LinkPollResultDTO(
                        link=link,
                        last_updated_at=datetime.fromisoformat(
                            data[LAST_UPDATED_FIELD_NAME].replace("Z", "+00:00")
                        ),
                    )
                case 403:
                    msg = "Forbidden error"
                    raise IntegrationError(msg)
                case 404:
                    msg = f"Ссылка {link.url} не существует"
                    raise LinkIsIncorrectError(msg=msg)
                case _:
                    msg = f"Непредвиденный статус код {response.status_code}"
                    raise IntegrationError(msg)

    async def get_many(
        self, links: list[GitHubLink]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]:
        """Возвращает уведомления, связанные с несколькими ссылками.

        Args:
            links (list[GitHubLink]): список ссылок

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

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
