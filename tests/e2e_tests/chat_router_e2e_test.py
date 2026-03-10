import httpx
import pytest

from infrastructure.rest_server.exception_handlers import ApiErrorCode
from infrastructure.schemas.schemas import ApiErrorResponse


@pytest.mark.e2e
def test_add_and_delete_chat(
    client: httpx.Client,
) -> None:
    """Тестирует успешное добавление и удаление чата."""
    response = client.post(
        "/tg-chat/1",
    )

    assert response.status_code == 200  # noqa: PLR2004

    response = client.delete(
        "/tg-chat/1",
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.get("/links", headers={"Tg-Chat-Id": "1"})

    response_shema = ApiErrorResponse.model_validate(response.json())

    assert response_shema.description == "Чат не существует"
    assert response_shema.code == ApiErrorCode.CHAT_DOES_NOT_EXIST
    assert response_shema.exception_name == "ChatDoesNotExistError"
    assert response_shema.stacktrace == []

    assert response.status_code == 404  # noqa: PLR2004


@pytest.mark.e2e
def test_invalid_delete_request(client: httpx.Client) -> None:
    """Тестирует DELETE запрос для несуществующего чата."""
    response = client.delete(
        "/tg-chat/1",
    )

    response_shema = ApiErrorResponse.model_validate(response.json())

    assert response_shema.description == "Чат не существует"
    assert response_shema.code == ApiErrorCode.CHAT_DOES_NOT_EXIST
    assert response_shema.exception_name == "ChatDoesNotExistError"
    assert response_shema.stacktrace == []

    assert response.status_code == 404  # noqa: PLR2004
