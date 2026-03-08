from urllib.parse import urlparse

from domain.links.abstract import AbstractLink
from errors.application import LinkIsIncorrectError

MINIMAL_PATH_PARTS = 2

STACKOVERFLOW_QUESTIONS_RESOURCE = "questions"
STACKOVERFLOW_ANSWERS_RESOURCE = "a"


class StackoverflowLink(AbstractLink):
    """Доменная модель для представления ссылки с stackoverflow.com."""

    def get_api_path(self) -> str:
        """Возвращает ссылку для получения данных по API.

        Raises
            LinkIsIncorrectError: при некорректной ссылке

        """
        post_id = self._get_post_id()
        return f"/posts/{post_id}"

    def _get_post_id(self) -> int:
        """Парсит ссылку и достает question_id из нее."""
        parsed = urlparse(self.url)
        path_parts = parsed.path.strip("/").split("/")

        if (
            len(path_parts) < MINIMAL_PATH_PARTS
            or path_parts[0]
            not in (
                STACKOVERFLOW_QUESTIONS_RESOURCE,
                STACKOVERFLOW_ANSWERS_RESOURCE,
            )
            or not path_parts[1].isdigit()
        ):
            msg = "Некорректная ссылка Stack Overflow"
            raise LinkIsIncorrectError(msg)

        return int(path_parts[1])
