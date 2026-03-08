from urllib.parse import urlparse

from domain.links.abstract import AbstractLink


class GitHubLink(AbstractLink):
    """Доменная модель для представления ссылок github.com."""

    def get_api_path(self) -> str:
        """Возвращает ссылку для получения данных по API."""
        parsed = urlparse(self.url)
        return parsed.path
