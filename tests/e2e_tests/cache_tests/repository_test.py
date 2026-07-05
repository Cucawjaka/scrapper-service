import asyncio

import pytest
from pydantic import HttpUrl

from infrastructure.repositories.cache.link import ListLinksResponseValkeyRepository
from infrastructure.schemas.schemas import LinkResponse, ListLinksResponse

data = ListLinksResponse(
    links=[
        LinkResponse(
            id="test", url=HttpUrl("http://www.example.com"), tags=["test"], filters=[]
        )
    ],
    size=1,
)


@pytest.mark.cache_test
@pytest.mark.asyncio
async def test_set_links_by_chat_id(
    list_link_repository: ListLinksResponseValkeyRepository,
) -> None:
    """Проверяет корректное сохранение данных в кэш."""
    empty_result = await list_link_repository.get_links_by_chat_id(1)
    assert empty_result is None

    await list_link_repository.set_links_by_chat_id(1, data)

    result = await list_link_repository.get_links_by_chat_id(1)
    assert result == data


@pytest.mark.cache_test
@pytest.mark.asyncio
async def test_get_expired_data(
    list_link_repository: ListLinksResponseValkeyRepository,
) -> None:
    """Проверяет удаление данных из кэша после ttl."""
    await list_link_repository.set_links_by_chat_id(1, data)

    result = await list_link_repository.get_links_by_chat_id(1)
    assert result == data

    await asyncio.sleep(2)

    empty_result = await list_link_repository.get_links_by_chat_id(1)
    assert empty_result is None


@pytest.mark.cache_test
@pytest.mark.asyncio
async def test_invalidate_cache_by_chat_id(
    list_link_repository: ListLinksResponseValkeyRepository,
) -> None:
    """Проверяет корректное удаление данных из теста."""
    await list_link_repository.set_links_by_chat_id(1, data)
    await list_link_repository.invalidate_cache_by_chat_id(1)

    result = await list_link_repository.get_links_by_chat_id(1)
    assert result is None
