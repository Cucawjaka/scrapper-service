from urllib.parse import urlparse

from domain.links.abstract import AbstractLink
from errors.application import LinkIsIncorrectError

MINIMAL_PATH_PARTS = 2

STACKOVERFLOW_QUESTIONS_RESOURCE = "questions"


class StackoverflowLink(AbstractLink):
    """Доменная модель для представления ссылки с stackoverflow.com."""

    def get_api_path(self) -> str:
        """Возвращает ссылку для получения данных по API.

        Raises
            LinkIsIncorrectError: при некорректной ссылке

        """
        question_id = self._get_question_id()
        return f"questions/{question_id}"

    def _get_question_id(self) -> int:
        """Парсит ссылку и достает question_id из нее."""
        parsed = urlparse(self.url)
        path_parts = parsed.path.strip("/").split("/")

        if (
            len(path_parts) < MINIMAL_PATH_PARTS
            or path_parts[0] not in (STACKOVERFLOW_QUESTIONS_RESOURCE,)
            or not path_parts[1].isdigit()
        ):
            msg = "Некорректная ссылка Stack Overflow"
            raise LinkIsIncorrectError(msg)

        return int(path_parts[1])

    def get_answers_api_path(self) -> str:
        """Возвращает ссылку для получения ответов на вопрос по API.

        Raises
            LinkIsIncorrectError: при некорректной ссылке

        """
        question_id = self._get_question_id()
        return f"questions/{question_id}/answers"

    def get_comments_api_path(self) -> str:
        """Возвращает ссылку для получения комментариев к посту по API.

        Raises
            LinkIsIncorrectError: при некорректной ссылке

        """
        question_id = self._get_question_id()
        return f"questions/{question_id}/comments"
