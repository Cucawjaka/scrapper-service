from datetime import datetime
from typing import Any

import httpx
import structlog

from application.dto.poll import (
    GithubAPIContentDTO,
    GithubCheckUpdateDTO,
    GithubEventType,
)
from domain.links.github import GitHubLink
from errors.application import (
    IntegrationError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
)
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient
from infrastructure.metrics.metrics import observe_request_duration

logger = structlog.get_logger()

LAST_UPDATED_FIELD_NAME = "updated_at"
CREATED_AT_FIELD_NAME = "created_at"


class GitHubAPIClient:
    """Клиент для работы с сайтом github.com."""

    def __init__(self, client: ProtectedHTTPClient) -> None:
        self._client = client

    def _raise_for_status(self, response: httpx.Response, link: GitHubLink) -> None:
        match response.status_code:
            case 200:
                return
            case 403:
                msg = "Forbidden error"
                raise IntegrationError(msg)
            case 404:
                msg = f"Ссылка {link.url} не существует"
                raise LinkIsIncorrectError(msg=msg)
            case _:
                msg = f"Непредвиденный статус код {response.status_code}"
                raise IntegrationError(msg)

    @observe_request_duration(scope="external_source", scope_type="github.com")
    async def get(self, link: GitHubLink) -> GithubCheckUpdateDTO:
        """Возвращает время уведомления, связанное с ссылкой.

        Args:
            link (GitHubLink): класс представляющий ссылку

        Returns:
            GithubCheckUpdateDTO: DTO с информацией о последнем обновлении ссылки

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
            msg = "Превышено количество попыток запросов к API github.com"
            raise IntegrationError(msg) from e

        self._raise_for_status(response, link)

        data: dict[str, Any] = response.json()

        if LAST_UPDATED_FIELD_NAME not in data:
            msg = f"Ссылка {link.url} не поддерживается"
            raise LinkIsNotSupportedError(msg=msg)

        return GithubCheckUpdateDTO(
            link=link,
            last_updated_at=datetime.fromisoformat(
                data[LAST_UPDATED_FIELD_NAME].replace("Z", "+00:00")
            ),
        )

    @observe_request_duration(scope="external_source", scope_type="github.com")
    async def get_events(
        self, link: GitHubLink, fromdate: datetime
    ) -> tuple[GithubAPIContentDTO, ...]:
        """Возвращает события, которые произошли в репозитории по ссылке.

        Args:
            link (GitHubLink): ссылка на репозиторий
            fromdate (datetime): дата, с которой нужно получить события

        Returns:
            tuple[GithubAPIContentDTO, ...]: кортеж с событиями

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        try:
            response = await self._client.send_request(
                method="GET",
                path=link.get_issues_path(),
                params={"since": fromdate.isoformat(), "state": "all"},
            )
        except RetryableHTTPError as e:
            msg = "Превышено количество попыток запросов к API github.com"
            raise IntegrationError(msg) from e

        self._raise_for_status(response, link)

        data: list[dict[str, Any]] = response.json()

        events: list[GithubAPIContentDTO] = []
        for item in data:
            type_ = (
                GithubEventType.PULL_REQUEST
                if "pull_request" in item
                else GithubEventType.ISSUE
            )

            event = GithubAPIContentDTO(
                type=type_,
                username=item["user"]["login"],
                created_at=datetime.fromisoformat(
                    item[CREATED_AT_FIELD_NAME].replace("Z", "+00:00")
                ),
                updated_at=datetime.fromisoformat(
                    item[LAST_UPDATED_FIELD_NAME].replace("Z", "+00:00")
                ),
                preview=(item.get("body") or "")[:200],
                event_name=item["title"],
            )
            events.append(event)
        return tuple(events)
