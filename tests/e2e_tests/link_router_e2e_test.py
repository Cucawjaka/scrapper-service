import httpx
import pytest


@pytest.mark.e2e
def test_add_and_get_link(client: httpx.Client) -> None:
    """Тестирует добавление и получение ссылки."""
    response = client.post(
        "/tg-chat/1",
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.get("/links", headers={"Tg-Chat-Id": "1"})

    assert response.status_code == 200  # noqa: PLR2004


@pytest.mark.e2e
def test_add_and_delete_link(client: httpx.Client) -> None:
    """Тестирует успешое добавление и удаление ссылки."""
    response = client.post(
        "/tg-chat/1",
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.request(
        "DELETE",
        "/links",
        json={"link": "https://github.com/octocat/Hello-World"},
        headers={"Tg-Chat-Id": "1"},
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.get("/links", headers={"Tg-Chat-Id": "1"})
    assert response.status_code == 200  # noqa: PLR2004


@pytest.mark.e2e
def test_delete_link_with_non_existent_chat(client: httpx.Client) -> None:
    """Тестирует добавление и удаление ссылки."""
    response = client.post(
        "/tg-chat/1",
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.request(
        "DELETE",
        "/links",
        json={"link": "https://github.com/octocat/Hello-World"},
        headers={"Tg-Chat-Id": "999"},
    )
    assert response.status_code == 404  # noqa: PLR2004

    response = client.get("/links", headers={"Tg-Chat-Id": "1"})
    assert response.status_code == 200  # noqa: PLR2004


@pytest.mark.e2e
def test_add_link_to_non_existent_chat(client: httpx.Client) -> None:
    """Тестирует lобавление ссылки в несуществующий чат."""
    response = client.post(
        "/tg-chat/1",
    )
    assert response.status_code == 200  # noqa: PLR2004

    response = client.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "2"},
    )
    assert response.status_code == 404  # noqa: PLR2004
