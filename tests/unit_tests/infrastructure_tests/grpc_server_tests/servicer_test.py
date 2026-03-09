import grpc
import pytest
from google.protobuf.empty_pb2 import Empty
from grpc.aio import ServicerContext
from pytest_mock import MockerFixture, MockType

import infrastructure.grpc.protos.scrapper_service.scrapper_service_pb2 as pb2
from application.dto.link import LinkDTO
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
    NotFoundError,
)
from infrastructure.enums.api_error_codes import ApiErrorCode
from infrastructure.grpc_server.servicer import ScrapperServiceServicer
from infrastructure.schemas.schemas import ApiErrorResponse


@pytest.fixture
def mock_context(mocker: MockerFixture) -> MockType:
    """Создает мок grpc контекста."""
    context = mocker.Mock(spec=ServicerContext)
    context.abort = mocker.AsyncMock()
    return context


@pytest.fixture
def mock_use_case(mocker: MockerFixture) -> MockType:
    """Создает мок use case с методом execute()."""
    use_case = mocker.Mock()
    use_case.execute = mocker.AsyncMock()
    return use_case


@pytest.mark.asyncio
async def test_register_chat(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет успешную регистрацию чата."""
    logger_info_mock = mocker.patch("infrastructure.grpc_server.servicer.logger.info")

    result = await ScrapperServiceServicer()._register_chat(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    assert isinstance(result, Empty)
    mock_use_case.execute.assert_awaited_once_with(chat_id=1)
    logger_info_mock.assert_called_once_with(
        "Получен запрос на регистрацию чата",
        chat_id=1,
    )
    mock_context.abort.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_chat_with_chat_is_already_register_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку ChatIsAlreadyRegisterError."""
    mock_use_case.execute.side_effect = ChatIsAlreadyRegisterError("error")

    await ScrapperServiceServicer()._register_chat(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once()

    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.ALREADY_EXISTS
    assert error.code == ApiErrorCode.CHAT_ALREADY_REGISTERED.value
    assert error.description == "Чат уже существует"


@pytest.mark.asyncio
async def test_register_chat_with_unhandled_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку непредвиденной ошибки в RegisterChat."""
    mock_use_case.execute.side_effect = RuntimeError("error")

    await ScrapperServiceServicer()._register_chat(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once_with(
        grpc.StatusCode.INTERNAL,
        "internal server error",
    )


@pytest.mark.asyncio
async def test_delete_chat(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет успешное удаление чата."""
    logger_info_mock = mocker.patch("infrastructure.grpc_server.servicer.logger.info")

    result = await ScrapperServiceServicer()._delete_chat(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    assert isinstance(result, Empty)
    mock_use_case.execute.assert_awaited_once_with(1)
    logger_info_mock.assert_called_once_with(
        "Получен запрос на удаление чата",
        chat_id=1,
    )
    mock_context.abort.assert_not_awaited()


@pytest.mark.asyncio
async def test_delete_chat_with_chat_does_not_exist_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку ChatDoesNotExistError в DeleteChat."""
    mock_use_case.execute.side_effect = ChatDoesNotExistError("error")

    await ScrapperServiceServicer()._delete_chat(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once()
    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.NOT_FOUND
    assert error.code == ApiErrorCode.CHAT_DOES_NOT_EXIST.value
    assert error.description == "Чат не существует"


@pytest.mark.asyncio
async def test_delete_chat_with_unhandled_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку непредвиденной ошибки в DeleteChat."""
    mock_use_case.execute.side_effect = RuntimeError("error")

    await ScrapperServiceServicer()._delete_chat(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once_with(
        grpc.StatusCode.INTERNAL,
        "internal server error",
    )


@pytest.mark.asyncio
async def test_get_tracked_links(
    mocker: MockerFixture,
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет успешное получение списка ссылок."""
    link1 = LinkDTO(
        link=mocker.Mock(
            id="1",
            url="https://example.com",
        ),
        tags=[],
        chat_id=1,
    )
    link2 = LinkDTO(
        link=mocker.Mock(
            id="2",
            url="https://github.com",
        ),
        tags=["work"],
        chat_id=1,
    )

    mock_use_case.execute.return_value = [link1, link2]

    result = await ScrapperServiceServicer()._get_tracked_links(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    assert isinstance(result, pb2.ListLinksResponse)
    assert result.size == len(result.links)
    assert [item.url for item in result.links] == [
        "https://example.com",
        "https://github.com",
    ]


@pytest.mark.asyncio
async def test_get_tracked_links_with_chat_does_not_exist_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку ChatDoesNotExistError в GetTrackedLinks."""
    mock_use_case.execute.side_effect = ChatDoesNotExistError("error")

    await ScrapperServiceServicer()._get_tracked_links(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once()
    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.NOT_FOUND
    assert error.code == ApiErrorCode.CHAT_DOES_NOT_EXIST.value
    assert error.description == "Чат не существует"


@pytest.mark.asyncio
async def test_get_tracked_links_with_unhandled_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку непредвиденной ошибки в GetTrackedLinks."""
    mock_use_case.execute.side_effect = RuntimeError("error")

    await ScrapperServiceServicer()._get_tracked_links(
        request=pb2.ChatInfo(chat_id=1),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once_with(
        grpc.StatusCode.INTERNAL,
        "internal server error",
    )


@pytest.mark.asyncio
async def test_track_link(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет успешное добавление ссылки в отслеживание."""
    link_factory = mocker.Mock()
    domain_link = mocker.Mock(
        id="1",
        url="https://github.com/octocat/Hello-World",
    )
    link_factory.create.return_value = domain_link

    result = await ScrapperServiceServicer()._track_link(
        request=pb2.AddLinkRequest(
            link="https://github.com/octocat/Hello-World",
            tags=["work"],
            filters=[],
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
        link_factory=link_factory,
    )

    assert isinstance(result, pb2.LinkResponse)
    assert result.id == "1"
    assert result.url == "https://github.com/octocat/Hello-World"
    assert list(result.tags) == ["work"]
    assert list(result.filters) == []

    link_factory.create.assert_called_once_with(
        str_link="https://github.com/octocat/Hello-World",
    )
    mock_use_case.execute.assert_awaited_once()
    passed_dto = mock_use_case.execute.await_args.kwargs["link"]
    assert passed_dto.chat_id == 1
    assert passed_dto.link is domain_link


@pytest.mark.asyncio
async def test_track_link_with_validation_error(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку ошибки валидации входной ссылки."""
    mock_link_factory = mocker.Mock()

    await ScrapperServiceServicer()._track_link(
        request=pb2.AddLinkRequest(
            link="not-url",
            tags=[],
            filters=[],
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
        link_factory=mock_link_factory,
    )

    mock_use_case.execute.assert_not_awaited()
    mock_context.abort.assert_awaited_once()

    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.INVALID_ARGUMENT
    assert error.code == ApiErrorCode.VALIDATION_ERROR.value
    assert error.description == "Некорректные параметры запроса"


@pytest.mark.asyncio
async def test_track_link_with_link_is_not_supported_error(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку LinkIsNotSupportedError в TrackLink."""
    link_factory = mocker.Mock()
    link_factory.create.return_value = mocker.Mock()
    mock_use_case.execute.side_effect = LinkIsNotSupportedError("error")

    await ScrapperServiceServicer()._track_link(
        request=pb2.AddLinkRequest(
            link="https://github.com/octocat/Hello-World",
            tags=[],
            filters=[],
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
        link_factory=link_factory,
    )

    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.INVALID_ARGUMENT
    assert error.code == ApiErrorCode.LINK_NOT_SUPPORTED.value
    assert error.description == "Ссылка не поддерживается"


@pytest.mark.asyncio
async def test_track_link_with_chat_does_not_exist_error(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку ChatDoesNotExistError в TrackLink."""
    link_factory = mocker.Mock()
    link_factory.create.return_value = mocker.Mock()
    mock_use_case.execute.side_effect = ChatDoesNotExistError("error")

    await ScrapperServiceServicer()._track_link(
        request=pb2.AddLinkRequest(
            link="https://github.com/octocat/Hello-World",
            tags=[],
            filters=[],
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
        link_factory=link_factory,
    )

    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.NOT_FOUND
    assert error.code == ApiErrorCode.CHAT_DOES_NOT_EXIST.value
    assert error.description == "Чат не существует"


@pytest.mark.asyncio
async def test_track_link_with_link_is_already_tracked_error(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку LinkIsAlreadyTrackedError в TrackLink."""
    link_factory = mocker.Mock()
    link_factory.create.return_value = mocker.Mock()
    mock_use_case.execute.side_effect = LinkIsAlreadyTrackedError("error")

    await ScrapperServiceServicer()._track_link(
        request=pb2.AddLinkRequest(
            link="https://github.com/octocat/Hello-World",
            tags=[],
            filters=[],
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
        link_factory=link_factory,
    )

    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.ALREADY_EXISTS
    assert error.code == ApiErrorCode.LINK_ALREADY_TRACKED.value
    assert error.description == "Ссылка уже отслеживается"


@pytest.mark.asyncio
async def test_track_link_with_link_is_incorrect_error(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку LinkIsIncorrectError в TrackLink."""
    link_factory = mocker.Mock()
    link_factory.create.return_value = mocker.Mock()
    mock_use_case.execute.side_effect = LinkIsIncorrectError("error")

    await ScrapperServiceServicer()._track_link(
        request=pb2.AddLinkRequest(
            link="https://github.com/octocat/Hello-World",
            tags=[],
            filters=[],
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
        link_factory=link_factory,
    )

    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.INVALID_ARGUMENT
    assert error.code == ApiErrorCode.LINK_INCORRECT.value
    assert error.description == "Ссылка не существует или некорректна"


@pytest.mark.asyncio
async def test_track_link_with_unhandled_error(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет обработку непредвиденной ошибки в TrackLink."""
    link_factory = mocker.Mock()
    link_factory.create.return_value = mocker.Mock()
    mock_use_case.execute.side_effect = RuntimeError("error")

    await ScrapperServiceServicer()._track_link(
        request=pb2.AddLinkRequest(
            link="https://github.com/octocat/Hello-World",
            tags=[],
            filters=[],
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
        link_factory=link_factory,
    )

    mock_context.abort.assert_awaited_once_with(
        grpc.StatusCode.INTERNAL,
        "internal server error",
    )


@pytest.mark.asyncio
async def test_untrack_link(
    mock_context: MockType,
    mock_use_case: MockType,
    mocker: MockerFixture,
) -> None:
    """Проверяет успешное удаление ссылки из отслеживания."""
    mock_use_case.execute.return_value = mocker.Mock(
        link=mocker.Mock(
            id="1",
            url="https://github.com/octocat/Hello-World",
        ),
        tags=["work"],
        filters=[],
    )

    result = await ScrapperServiceServicer()._untrack_link(
        request=pb2.RemoveLinkRequest(
            link="https://github.com/octocat/Hello-World",
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
    )

    assert isinstance(result, pb2.LinkResponse)
    assert result.id == "1"
    assert result.url == "https://github.com/octocat/Hello-World"
    assert list(result.tags) == ["work"]
    assert list(result.filters) == []


@pytest.mark.asyncio
async def test_untrack_link_with_validation_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку ошибки валидации входной ссылки в UntrackLink."""
    await ScrapperServiceServicer()._untrack_link(
        request=pb2.RemoveLinkRequest(
            link="not-url",
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_use_case.execute.assert_not_awaited()
    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.INVALID_ARGUMENT
    assert error.code == ApiErrorCode.VALIDATION_ERROR.value
    assert error.description == "Некорректные параметры запроса"


@pytest.mark.asyncio
async def test_untrack_link_with_not_found_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку NotFoundError в UntrackLink."""
    mock_use_case.execute.side_effect = NotFoundError("error")

    await ScrapperServiceServicer()._untrack_link(
        request=pb2.RemoveLinkRequest(
            link="https://github.com/octocat/Hello-World",
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once()

    status_code = mock_context.abort.await_args.args[0]
    details = mock_context.abort.await_args.kwargs["details"]
    error = ApiErrorResponse.model_validate_json(details)

    assert status_code == grpc.StatusCode.NOT_FOUND
    assert error.code == ApiErrorCode.NOT_FOUND.value
    assert error.description == "Чат не существует или ссылка не найдена"


@pytest.mark.asyncio
async def test_untrack_link_with_unhandled_error(
    mock_context: MockType,
    mock_use_case: MockType,
) -> None:
    """Проверяет обработку непредвиденной ошибки в UntrackLink."""
    mock_use_case.execute.side_effect = RuntimeError("error")

    await ScrapperServiceServicer()._untrack_link(
        request=pb2.RemoveLinkRequest(
            link="https://github.com/octocat/Hello-World",
            chat_id=1,
        ),
        context=mock_context,
        use_case=mock_use_case,
    )

    mock_context.abort.assert_awaited_once_with(
        grpc.StatusCode.INTERNAL,
        "internal server error",
    )
