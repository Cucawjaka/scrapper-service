from abc import ABC, abstractmethod
from uuid import uuid4


class AbstractLink(ABC):
    """Абстрактная доменная модель для работы с ссылками."""

    def __init__(self, url: str, tags: list[str], filters: list[str]) -> None:
        self._id = str(uuid4())
        self._url = url
        self._tags = tags
        self._filters = filters

    @property
    def id(self) -> str:
        """ID сущности."""
        return self._id

    @property
    def url(self) -> str:
        """Отслеживаемая ссылка."""
        return self._url

    @property
    def tags(self) -> list[str]:
        """Теги ссылки."""
        return self._tags

    @property
    def filters(self) -> list[str]:
        """Фильтры ссылки."""
        return self._filters

    @abstractmethod
    def get_api_path(self) -> str:
        """Возвращает путь для получения данных по API."""
        raise NotImplementedError
