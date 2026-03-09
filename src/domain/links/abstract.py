from abc import ABC, abstractmethod
from uuid import uuid4


class AbstractLink(ABC):
    """Абстрактная доменная модель для работы с ссылками."""

    def __init__(self, url: str) -> None:
        self._id = str(uuid4())
        self._url = url

    @property
    def id(self) -> str:
        """ID сущности."""
        return self._id

    @property
    def url(self) -> str:
        """Отслеживаемая ссылка."""
        return self._url

    @abstractmethod
    def get_api_path(self) -> str:
        """Возвращает путь для получения данных по API."""
        raise NotImplementedError
