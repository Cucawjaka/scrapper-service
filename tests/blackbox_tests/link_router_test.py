import uuid

from fastapi.testclient import TestClient
from pydantic import HttpUrl
from pytest_mock import MockerFixture

from infrastructure.schemas.schemas import LinkResponse, ListLinksResponse


def test_add_and_get_link(client: TestClient, mocker: MockerFixture) -> None:
    """Тестирует добавление и получение ссылки."""
    mocker.patch(
        "domain.links.abstract.uuid4",
        return_value=uuid.UUID("12345678-9012-3456-7890-123456789012"),
    )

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
    response_shema = LinkResponse.model_validate(response.json())
    assert response_shema == LinkResponse(
        id="12345678-9012-3456-7890-123456789012",
        url=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    response = client.get("/links", headers={"Tg-Chat-Id": "1"})
    response_shema = ListLinksResponse.model_validate(response.json())
    assert response_shema.links == [
        LinkResponse(
            id="12345678-9012-3456-7890-123456789012",
            url=HttpUrl("https://github.com/octocat/Hello-World"),
            tags=["work"],
            filters=[],
        )
    ]
    assert response_shema.size == 1
    assert response.status_code == 200  # noqa: PLR2004


def test_add_and_delete_link(client: TestClient, mocker: MockerFixture) -> None:
    """Тестирует успешое добавление и удаление ссылки."""
    mocker.patch(
        "domain.links.abstract.uuid4",
        return_value=uuid.UUID("12345678-9012-3456-7890-123456789012"),
    )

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
    response_shema = LinkResponse.model_validate(response.json())
    assert response_shema == LinkResponse(
        id="12345678-9012-3456-7890-123456789012",
        url=HttpUrl("https://github.com/octocat/Hello-World"),
        tags=["work"],
        filters=[],
    )

    response = client.get("/links", headers={"Tg-Chat-Id": "1"})
    response_shema = ListLinksResponse.model_validate(response.json())
    assert response_shema.links == []
    assert response_shema.size == 0
    assert response.status_code == 200  # noqa: PLR2004


def test_delete_link_with_non_existent_chat(
    client: TestClient, mocker: MockerFixture
) -> None:
    """Тестирует добавление и удаление ссылки."""
    mocker.patch(
        "domain.links.abstract.uuid4",
        return_value=uuid.UUID("12345678-9012-3456-7890-123456789012"),
    )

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
    response_shema = ListLinksResponse.model_validate(response.json())
    assert response_shema.links == [
        LinkResponse(
            id="12345678-9012-3456-7890-123456789012",
            url=HttpUrl("https://github.com/octocat/Hello-World"),
            tags=["work"],
            filters=[],
        )
    ]
    assert response_shema.size == 1


def test_add_link_to_non_existent_chat(
    client: TestClient, mocker: MockerFixture
) -> None:
    """Тестирует lобавление ссылки в несуществующий чат."""
    mocker.patch(
        "domain.links.abstract.uuid4",
        return_value=uuid.UUID("12345678-9012-3456-7890-123456789012"),
    )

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


def test_get_rate_limiting(client_with_limiter: TestClient) -> None:
    """Проверяет ограничение количества GET запросов."""
    client_with_limiter.get("/links", headers={"Tg-Chat-Id": "1"})
    client_with_limiter.get("/links", headers={"Tg-Chat-Id": "1"})
    response = client_with_limiter.get("/links", headers={"Tg-Chat-Id": "1"})

    assert response.status_code == 429  # noqa: PLR2004


def test_post_rate_limiting(client_with_limiter: TestClient) -> None:
    """Проверяет ограничение количества POST запросов."""
    client_with_limiter.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )
    client_with_limiter.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )
    response = client_with_limiter.post(
        "/links",
        json={
            "link": "https://github.com/octocat/Hello-World",
            "tags": ["work"],
            "filters": [],
        },
        headers={"Tg-Chat-Id": "1"},
    )

    assert response.status_code == 429  # noqa: PLR2004


def test_delete_rate_limiting(client_with_limiter: TestClient) -> None:
    """Проверяет ограничение количества DELETE запросов."""
    client_with_limiter.request(
        "DELETE",
        "/links",
        json={"link": "https://github.com/octocat/Hello-World"},
        headers={"Tg-Chat-Id": "999"},
    )
    client_with_limiter.request(
        "DELETE",
        "/links",
        json={"link": "https://github.com/octocat/Hello-World"},
        headers={"Tg-Chat-Id": "999"},
    )
    response = client_with_limiter.request(
        "DELETE",
        "/links",
        json={"link": "https://github.com/octocat/Hello-World"},
        headers={"Tg-Chat-Id": "999"},
    )

    assert response.status_code == 429  # noqa: PLR2004
