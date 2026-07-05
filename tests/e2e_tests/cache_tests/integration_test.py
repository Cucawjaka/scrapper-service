import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockType

from infrastructure.repositories.cache.link import ListLinksResponseValkeyRepository


@pytest.mark.cache_test
@pytest.mark.asyncio
async def test_invalidate_cache_after_track_link(
    client: TestClient,
    list_link_repository: ListLinksResponseValkeyRepository,
    list_links_use_case_execute_spy: MockType,
) -> None:
    """Проверяет инвалидацию кэша после добавления новой ссылки."""
    client.post("/tg-chat/1")
    client.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )

    client.get("/links", headers={"Tg-Chat-Id": "1"})

    assert await list_link_repository.get_links_by_chat_id(1) is not None
    list_links_use_case_execute_spy.assert_awaited_once()
    list_links_use_case_execute_spy.reset_mock()

    client.get("/links", headers={"Tg-Chat-Id": "1"})
    list_links_use_case_execute_spy.assert_not_awaited()
    list_links_use_case_execute_spy.reset_mock()

    client.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Spoon-Knife",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )

    assert await list_link_repository.get_links_by_chat_id(1) is None

    client.get("/links", headers={"Tg-Chat-Id": "1"})
    list_links_use_case_execute_spy.assert_awaited_once()
    list_links_use_case_execute_spy.reset_mock()


@pytest.mark.cache_test
@pytest.mark.asyncio
async def test_invalidate_cache_after_untrack_link(
    client: TestClient,
    list_link_repository: ListLinksResponseValkeyRepository,
    list_links_use_case_execute_spy: MockType,
) -> None:
    """Проверяет инвалидацию кэша после удаления ссылки."""
    client.post("/tg-chat/1")
    client.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )

    client.get("/links", headers={"Tg-Chat-Id": "1"})

    assert await list_link_repository.get_links_by_chat_id(1) is not None
    list_links_use_case_execute_spy.reset_mock()

    client.request(
        "DELETE",
        "/links",
        json={"link": "https://github.com/octocat/Hello-World"},
        headers={"Tg-Chat-Id": "1"},
    )

    assert await list_link_repository.get_links_by_chat_id(1) is None

    client.get("/links", headers={"Tg-Chat-Id": "1"})
    list_links_use_case_execute_spy.assert_awaited_once()
