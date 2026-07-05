from abc import ABC, abstractmethod
from uuid import UUID, uuid4


class AbstractLink(ABC):
    """Абстрактная доменная модель для работы с ссылками."""

    def __init__(self, url: str, id_: UUID | None = None) -> None:
        self._id = id_ or uuid4()
        self._url = url

    @property
    def id(self) -> UUID:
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

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, AbstractLink):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
