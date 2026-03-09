import pytest
from pydantic import HttpUrl
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.link import LinkDTO, LinkToDeleteDTO
from infrastructure.rest_server.api.link_router import (
    get_tracked_links,
    track_link,
    untrack_link,
)
from infrastructure.schemas.schemas import (
    AddLinkRequest,
    LinkResponse,
    RemoveLinkRequest,
)


@pytest.mark.asyncio
async def test_get_tracked_links(
    mocker: MockerFixture,
    mock_use_case: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на получение отслеживаемых ссылок."""
    link = mocker.Mock(
        link=mocker.Mock(
            id="1",
            url="https://github.com/octocat/Hello-World",
        ),
        url="https://github.com/octocat/Hello-World",
        tags=["work"],
        filters=[],
    )

    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.link_router.logger.info"
    )
    mock_use_case.execute.return_value = [link]

    result = await get_tracked_links(tg_chat_id=1, use_case=mock_use_case)

    assert result.size == 1
    assert result.links == [
        LinkResponse(
            id="1",
            url=HttpUrl("https://github.com/octocat/Hello-World"),
            tags=["work"],
            filters=[],
        )
    ]
    mock_use_case.execute.assert_awaited_once_with(chat_id=1)
    logger_info_mock.assert_called_once_with(
        "Запрос на получения списка ссылок получен",
        chat_id=1,
    )


@pytest.mark.asyncio
async def test_track_link(
    mocker: MockerFixture,
    mock_use_case: AsyncMockType,
    mock_link_factory: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на добавление ссылки в отслеживание."""
    body = AddLinkRequest(
        link=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    domain_link = mocker.Mock(id="1")
    mock_link_factory.create.return_value = domain_link

    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.link_router.logger.info"
    )

    result = await track_link(
        tg_chat_id=1,
        body=body,
        use_case=mock_use_case,
        link_factory=mock_link_factory,
    )

    assert result == LinkResponse(
        id="1",
        url=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    mock_link_factory.create.assert_called_once_with(
        str_link="https://github.com/octocat/Hello-World"
    )
    mock_use_case.execute.assert_awaited_once()

    execute_call = mock_use_case.execute.await_args.kwargs["link"]
    assert isinstance(execute_call, LinkDTO)
    assert execute_call.chat_id == 1

    logger_info_mock.assert_called_once_with(
        "Получен запрос на отслеживание ссылки",
        chat_id=1,
        link=HttpUrl("https://github.com/octocat/Hello-World"),
    )


@pytest.mark.asyncio
async def test_untrack_link(
    mocker: MockerFixture,
    mock_use_case: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на удаление ссылки из отслеживания."""
    body = RemoveLinkRequest(link=HttpUrl("https://github.com/octocat/Hello-World"))

    mock_use_case.execute.return_value = mocker.Mock(
        link=mocker.Mock(id="1"),
        tags=["work"],
        filters=[],
    )

    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.link_router.logger.info"
    )

    result = await untrack_link(tg_chat_id=1, body=body, use_case=mock_use_case)

    assert result == LinkResponse(
        id="1",
        url=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    mock_use_case.execute.assert_awaited_once_with(
        link_delete_dto=LinkToDeleteDTO(
            url="https://github.com/octocat/Hello-World",
            chat_id=1,
        )
    )
    logger_info_mock.assert_called_once_with(
        "Получен запрос на удаление ссылки",
        chat_id=1,
        link=HttpUrl("https://github.com/octocat/Hello-World"),
    )
