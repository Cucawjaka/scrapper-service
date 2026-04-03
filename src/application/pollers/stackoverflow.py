import asyncio

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import (
    PollingRequestDTO,
    PollingResultDTO,
    StackoverflowCheckUpdateDTO,
    StackoverflowEventDTO,
)
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from domain.links.abstract import AbstractLink
from domain.links.stackoverflow import StackoverflowLink
from errors.application import (
    IntegrationError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
)


class StackoverflowPoller:
    """Класс для проверки состояния Stackoverflow-ссылок."""

    def __init__(self, client: IStackoverflowClient) -> None:
        self._client = client

    async def _check_update(
        self, link: PollingRequestDTO[StackoverflowLink]
    ) -> PollingResultDTO[StackoverflowCheckUpdateDTO]:
        result = await self._client.get(link.link)

        return PollingResultDTO(
            check_update_dto=result,
            prev_last_updated_at=link.last_updated_at,
        )

    async def _poll_one(
        self, link: PollingRequestDTO[StackoverflowLink]
    ) -> LinkPollResultDTO:
        result = await self._check_update(link)

        if result.check_update_dto.last_updated_at == result.prev_last_updated_at:
            return LinkPollResultDTO(
                link=result.check_update_dto.link,
                last_updated_at=result.check_update_dto.last_updated_at,
            )

        comments = await self._client.get_comments(
            result.check_update_dto.link,
            fromdate=result.prev_last_updated_at,
            todate=result.check_update_dto.last_updated_at,
        )
        answers = await self._client.get_answers(
            result.check_update_dto.link,
            fromdate=result.prev_last_updated_at,
            todate=result.check_update_dto.last_updated_at,
        )

        return LinkPollResultDTO(
            link=result.check_update_dto.link,
            last_updated_at=result.check_update_dto.last_updated_at,
            events=tuple(
                StackoverflowEventDTO(
                    topic=result.check_update_dto.title,
                    type=event.type,
                    username=event.username,
                    created_at=event.created_at,
                    preview=event.preview,
                )
                for event in (comments + answers)
            ),
        )

    async def poll_many(
        self, links: list[PollingRequestDTO[StackoverflowLink]]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, Exception]]:
        """Возвращает уведомления, связанные с несколькими ссылками.

        Args:
            links (list[PollingRequestDTO[StackoverflowLink]]): список запросов на опрос
                Stackoverflow-ссылок.

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        """
        tasks = await asyncio.gather(
            *(self._poll_one(link) for link in links), return_exceptions=True
        )

        expected_errors = (
            IntegrationError,
            LinkIsIncorrectError,
            LinkIsNotSupportedError,
        )

        results: list[LinkPollResultDTO] = []
        errors: dict[AbstractLink, Exception] = {}

        for link, result in zip(links, tasks, strict=True):
            if isinstance(result, expected_errors):
                errors[link.link] = result
            elif isinstance(result, BaseException):
                raise result
            else:
                results.append(result)

        return results, errors
