from urllib.parse import urlparse

from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink
from errors.application import LinkIsNotSupportedError


class LinkFactory:
    """Фабрика для создания доменных моделей ссылок."""

    def __init__(self) -> None:
        self._domain_to_link: dict[str, type[AbstractLink]] = {
            "github.com": GitHubLink,
            "stackoverflow.com": StackoverflowLink,
        }

    def create(
        self, str_link: str, tags: list[str], filters: list[str]
    ) -> AbstractLink:
        """Создает класс ссылки.

        Args:
            str_link (str): ссылка в виде строки
            tags (list[str]): теги ссылки
            filters (list[str]): фильтры ссылки

        Raises:
            LinkIsNotSupportedError: при попытке создания неподдерживаемой ссылки

        Returns:
            AbstractLink: экземпляр класса ссылки

        """
        parsed = urlparse(str_link)
        domain = (parsed.hostname or "").lower()
        if domain.startswith("www."):
            domain = domain[4:]

        link_cls = self._domain_to_link.get(domain)
        if link_cls is None:
            msg = f"Неподдерживаемый тип ссылки: {domain}"
            raise LinkIsNotSupportedError(msg)

        return link_cls(url=str_link, tags=tags, filters=filters)
