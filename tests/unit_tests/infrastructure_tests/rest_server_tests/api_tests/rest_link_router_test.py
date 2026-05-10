import pytest
from pydantic import HttpUrl
from pytest_mock import AsyncMockType, MockerFixture

from infrastructure.rest_server.api.link_router import (
    get_tracked_links,
    track_link,
    untrack_link,
)
from infrastructure.schemas.schemas import (
    AddLinkRequest,
    LinkResponse,
    ListLinksResponse,
    RemoveLinkRequest,
)


@pytest.mark.asyncio
async def test_get_tracked_links(
    mocker: MockerFixture,
    mock_handler: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на получение отслеживаемых ссылок."""
    response = ListLinksResponse(
        links=[
            LinkResponse(
                id="1",
                url=HttpUrl("https://github.com/octocat/Hello-World"),
                tags=["work"],
                filters=[],
            )
        ],
        size=1,
    )

    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.link_router.logger.info"
    )
    mock_handler.handle.return_value = response

    result = await get_tracked_links.__wrapped__(
        tg_chat_id=1,
        handler=mock_handler,
        request=mocker.Mock(),
        response=mocker.Mock(),
    )

    assert result == response
    mock_handler.handle.assert_awaited_once_with(chat_id=1)
    logger_info_mock.assert_called_once_with(
        "Запрос на получения списка ссылок получен",
        chat_id=1,
    )


@pytest.mark.asyncio
async def test_track_link(
    mocker: MockerFixture,
    mock_handler: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на добавление ссылки в отслеживание."""
    body = AddLinkRequest(
        link=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    response = LinkResponse(
        id="1",
        url=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.link_router.logger.info"
    )

    mock_handler.handle.return_value = response

    result = await track_link.__wrapped__(
        tg_chat_id=1,
        body=body,
        handler=mock_handler,
        request=mocker.Mock(),
        response=mocker.Mock(),
    )

    assert result == response

    mock_handler.handle.assert_awaited_once_with(
        chat_id=1,
        body=body,
    )

    logger_info_mock.assert_called_once_with(
        "Получен запрос на отслеживание ссылки",
        chat_id=1,
        link=HttpUrl("https://github.com/octocat/Hello-World"),
    )


@pytest.mark.asyncio
async def test_untrack_link(
    mocker: MockerFixture,
    mock_handler: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на удаление ссылки из отслеживания."""
    body = RemoveLinkRequest(link=HttpUrl("https://github.com/octocat/Hello-World"))

    response = LinkResponse(
        id="1",
        url=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    mock_handler.handle.return_value = response

    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.link_router.logger.info"
    )

    result = await untrack_link.__wrapped__(
        tg_chat_id=1,
        body=body,
        handler=mock_handler,
        request=mocker.Mock(),
        response=mocker.Mock(),
    )

    assert result == response

    mock_handler.handle.assert_awaited_once_with(
        chat_id=1,
        body=body,
    )
    logger_info_mock.assert_called_once_with(
        "Получен запрос на удаление ссылки",
        chat_id=1,
        link=HttpUrl("https://github.com/octocat/Hello-World"),
    )
