from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class LinkResponse(BaseModel):
    """Модель ответа API с информацией о конкретной ссылке."""

    id: str
    url: HttpUrl
    tags: list[str]
    filters: list[str]


class ApiErrorResponse(BaseModel):
    """Модель для описания структуры ответа при возникновении ошибки в API."""

    model_config = ConfigDict(populate_by_name=True)

    description: str
    code: str
    exception_name: str = Field(
        serialization_alias="exceptionName", validation_alias="exceptionName"
    )
    exception_message: str = Field(
        serialization_alias="exceptionMessage", validation_alias="exceptionMessage"
    )
    stacktrace: list[str]


class AddLinkRequest(BaseModel):
    """Модель запроса API для добавления новой ссылки."""

    link: HttpUrl
    tags: list[str]
    filters: list[str]


class ListLinksResponse(BaseModel):
    """Модель для ответа API при запросе списка ссылок."""

    links: list[LinkResponse]
    size: int


class RemoveLinkRequest(BaseModel):
    """Модель запроса API для удаления ссылки из отслеживания."""

    link: HttpUrl
