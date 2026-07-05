from application.dto.notification import LinkPollResultDTO
from application.dto.poll import GithubEventDTO, StackoverflowEventDTO
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink
from errors.application import LinkIsNotSupportedError


class FormatterService:
    """Сервис для формирования текстов уведомлений."""

    def format(self, link_dto: LinkPollResultDTO) -> str:
        """На основе dto формирует сообщение для пользователя.

        Args:
            link_dto (LinkPollResultDTO): dto для форматирования текста уведомления

        Raises:
            LinkIsNotSupportedError: при попытке обработать неподдерживаемый тип ссылки

        Returns:
            str: сообзщение для пользователя

        """
        if isinstance(link_dto.link, StackoverflowLink):
            return self._format_stackoverflow(link_dto)
        if isinstance(link_dto.link, GitHubLink):
            return self._format_github(link_dto)

        msg = "Форматирование для данного типа ссылки не реализовано"
        raise LinkIsNotSupportedError(msg)

    def _format_stackoverflow(self, link_dto: LinkPollResultDTO) -> str:
        events: list[StackoverflowEventDTO] = [
            event
            for event in link_dto.events
            if isinstance(event, StackoverflowEventDTO)
        ]

        if not events:
            return f"Обновление по ссылке {link_dto.link.url}"

        topic = events[0].topic

        return (
            f"Обновление по ссылке {link_dto.link.url}!\n"
            f"Автор: {events[0].username}\n"
            f"Тема вопроса: {topic}\n"
            f"События:\n"
            + "\n".join(
                (
                    f"- {event.type} создано в {event.created_at}"
                    f"\n  Предпросмотр: {event.preview}"
                )
                for event in events
            )
        )

    def _format_github(self, link_dto: LinkPollResultDTO) -> str:
        events: list[GithubEventDTO] = [
            event for event in link_dto.events if isinstance(event, GithubEventDTO)
        ]

        if not events:
            return f"Обновление по ссылке {link_dto.link.url}"

        return (
            f"Обновление по ссылке {link_dto.link.url}!\n"
            f"Автор: {events[0].username}\n"
            f"События:\n"
            + "\n".join(
                (
                    f"- {event.type} создано в {event.created_at}"
                    f"\n Название {event.type}: {event.event_name}"
                    f"\n  Предпросмотр: {event.preview}"
                )
                for event in events
            )
        )
