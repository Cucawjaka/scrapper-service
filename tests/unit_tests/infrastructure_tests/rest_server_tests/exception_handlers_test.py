import json

import pytest
from fastapi.exceptions import RequestValidationError
from pytest_mock import MockerFixture

from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
    NotFoundError,
)
from infrastructure.enums.api_error_codes import ApiErrorCode
from infrastructure.rest_server.exception_handlers import (
    chat_does_not_exist_exception_handler,
    chat_is_already_register_exception_handler,
    link_is_already_tracked_exception_handler,
    link_is_incorrect_exception_handler,
    link_is_not_supported_exception_handler,
    not_found_exception_handler,
    validation_exception_handler,
)


@pytest.mark.asyncio
async def test_validation_exception_handler(mocker: MockerFixture) -> None:
    """Проверяет обработку RequestValidationError."""
    mocker.patch("infrastructure.rest_server.exception_handlers.logger")
    errors = [
        {
            "type": "missing",
            "loc": ("body", "url"),
            "msg": "Field required",
            "input": None,
        }
    ]

    result = await validation_exception_handler(
        request=mocker.Mock(),
        exc=RequestValidationError(errors),
    )

    assert result.status_code == 400  # noqa: PLR2004
    body = json.loads(result.body)

    assert body == {
        "description": "Некорректные параметры запроса",
        "code": ApiErrorCode.VALIDATION_ERROR,
        "exceptionName": "RequestValidationError",
        "exceptionMessage": str(errors),
        "stacktrace": [],
    }


@pytest.mark.asyncio
async def test_chat_does_not_exist_exception_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку ChatDoesNotExistError."""
    mocker.patch("infrastructure.rest_server.exception_handlers.logger")

    result = await chat_does_not_exist_exception_handler(
        request=mocker.Mock(),
        exc=ChatDoesNotExistError("error"),
    )

    assert result.status_code == 404  # noqa: PLR2004
    body = json.loads(result.body)

    assert body["description"] == "Чат не существует"
    assert body["code"] == ApiErrorCode.CHAT_DOES_NOT_EXIST
    assert body["exceptionName"] == "ChatDoesNotExistError"
    assert body["exceptionMessage"] == "error"


@pytest.mark.asyncio
async def test_not_found_exception_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку NotFoundError."""
    mocker.patch("infrastructure.rest_server.exception_handlers.logger")

    result = await not_found_exception_handler(
        request=mocker.Mock(),
        exc=NotFoundError("error"),
    )

    assert result.status_code == 404  # noqa: PLR2004
    body = json.loads(result.body)

    assert body["description"] == "Чат не существует или ссылка не найдена"
    assert body["code"] == ApiErrorCode.NOT_FOUND
    assert body["exceptionName"] == "NotFoundError"
    assert body["exceptionMessage"] == "error"


@pytest.mark.asyncio
async def test_chat_is_already_register_exception_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку ChatIsAlreadyRegisterError."""
    mocker.patch("infrastructure.rest_server.exception_handlers.logger")

    result = await chat_is_already_register_exception_handler(
        request=mocker.Mock(),
        exc=ChatIsAlreadyRegisterError("error"),
    )

    assert result.status_code == 409  # noqa: PLR2004
    body = json.loads(result.body)

    assert body["description"] == "Чат уже существует"
    assert body["code"] == ApiErrorCode.CHAT_ALREADY_REGISTERED
    assert body["exceptionName"] == "ChatIsAlreadyRegisterError"
    assert body["exceptionMessage"] == "error"


@pytest.mark.asyncio
async def test_link_is_already_tracked_exception_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку LinkIsAlreadyTrackedError."""
    mocker.patch("infrastructure.rest_server.exception_handlers.logger")

    result = await link_is_already_tracked_exception_handler(
        request=mocker.Mock(),
        exc=LinkIsAlreadyTrackedError("error"),
    )

    assert result.status_code == 409  # noqa: PLR2004
    body = json.loads(result.body)

    assert body["description"] == "Ссылка уже отслеживается"
    assert body["code"] == ApiErrorCode.LINK_ALREADY_TRACKED
    assert body["exceptionName"] == "LinkIsAlreadyTrackedError"
    assert body["exceptionMessage"] == "error"


@pytest.mark.asyncio
async def test_link_is_not_supported_exception_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку LinkIsNotSupportedError."""
    mocker.patch("infrastructure.rest_server.exception_handlers.logger")

    result = await link_is_not_supported_exception_handler(
        request=mocker.Mock(),
        exc=LinkIsNotSupportedError("error"),
    )

    assert result.status_code == 400  # noqa: PLR2004
    body = json.loads(result.body)

    assert body["description"] == "Ссылка не поддерживается"
    assert body["code"] == ApiErrorCode.LINK_NOT_SUPPORTED
    assert body["exceptionName"] == "LinkIsNotSupportedError"
    assert body["exceptionMessage"] == "error"


@pytest.mark.asyncio
async def test_link_is_incorrect_exception_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку LinkIsIncorrectError."""
    mocker.patch("infrastructure.rest_server.exception_handlers.logger")

    result = await link_is_incorrect_exception_handler(
        request=mocker.Mock(),
        exc=LinkIsIncorrectError("error"),
    )

    assert result.status_code == 400  # noqa: PLR2004
    body = json.loads(result.body)

    assert body["description"] == "Ссылка не существует или некорректна"
    assert body["code"] == ApiErrorCode.LINK_INCORRECT
    assert body["exceptionName"] == "LinkIsIncorrectError"
    assert body["exceptionMessage"] == "error"
