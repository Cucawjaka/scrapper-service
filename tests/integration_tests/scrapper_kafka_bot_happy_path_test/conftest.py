import asyncio
import os
import shutil
from collections.abc import AsyncGenerator, Generator
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path

import docker
import httpx
import pytest
import pytest_asyncio
from testcontainers.compose import DockerCompose

from application.dto.link import LinkDTO, LinkPollStateDTO
from domain.links.github import GitHubLink

from .setup.db import add_link
from .setup.github import setup_github_mock
from .setup.telegram import setup_telegram_mock

MOCK_TELEGRAM_STATUS_URL = "http://localhost:18080/mockserver/status"
MOCK_GITHUB_STATUS_URL = "http://localhost:18081/mockserver/status"
HTTP_READY_STATUS_THRESHOLD = 500
RETRY_TIMEOUT_SECONDS = 60.0
RETRY_SLEEP_SECONDS = 1.0

TEST_DIR = Path(__file__).resolve().parent
BOT_TOKEN = "123456:TESTTOKEN"  # noqa: S105


@pytest.fixture(scope="session", autouse=True)
def ensure_docker_available() -> None:
    """Проверяет доступность демона."""
    os.environ.setdefault(
        "DOCKER_HOST",
        "unix:///home/cucawjaka/.docker/desktop/docker.sock",
    )
    os.environ.setdefault("TESTCONTAINERS_RYUK_DISABLED", "true")

    docker_bin = shutil.which("docker")
    if docker_bin is None:
        pytest.skip("Docker CLI is not installed or not found in PATH")

    try:
        client = docker.from_env()
        client.ping()
    except Exception as error:  # noqa: BLE001
        pytest.skip(f"Docker daemon is unavailable: {error}")


@pytest.fixture(scope="session", autouse=True)
def docker_compose_stack(
    ensure_docker_available: None,  # noqa: ARG001
) -> Generator[tuple[DockerCompose, DockerCompose, DockerCompose], None, None]:
    """Поднимает infra без bot; bot запускается отдельно после настройки моков."""
    infra_compose = DockerCompose(
        context=str(TEST_DIR),
        compose_file_name="docker-compose.yml",
        env_file=".env.test",
        build=True,
        wait=True,
        services=[
            "database",
            "kafka1",
            "kafka-migrations",
            "schema-registry",
            "redis",
            "mock-telegram",
            "mock-github",
        ],
    )
    migrations_compose = DockerCompose(
        context=str(TEST_DIR),
        compose_file_name="docker-compose.yml",
        env_file=".env.test",
        build=True,
        wait=False,
        services=["migrations"],
    )
    main_compose = DockerCompose(
        context=str(TEST_DIR),
        compose_file_name="docker-compose.yml",
        env_file=".env.test",
        build=True,
        wait=True,
        services=[
            "bot",
            "scrapper",
        ],
    )

    with infra_compose:
        yield infra_compose, migrations_compose, main_compose


async def _wait_until_http_available(url: str, timeout_seconds: float = 60.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout_seconds
    last_error: Exception | None = None

    async with httpx.AsyncClient(timeout=5.0) as client:
        while asyncio.get_running_loop().time() < deadline:
            try:
                response = await client.get(url)
                if response.status_code < HTTP_READY_STATUS_THRESHOLD:
                    return
            except Exception as error:  # noqa: BLE001
                last_error = error

            await asyncio.sleep(RETRY_SLEEP_SECONDS)

    msg = (
        f"Сервис {url} не стал доступен за {timeout_seconds} сек. "
        f"Ошибка: {last_error}"
    )
    raise RuntimeError(msg)


async def _wait_until_service_exited_successfully(
    compose: DockerCompose,
    service_name: str,
    timeout_seconds: float = 60.0,
) -> None:
    deadline = asyncio.get_running_loop().time() + timeout_seconds
    last_error: Exception | None = None

    while asyncio.get_running_loop().time() < deadline:
        try:
            container = compose.get_container(
                service_name=service_name,
                include_all=True,
            )
        except Exception as error:  # noqa: BLE001
            last_error = error
        else:
            if container.State == "exited":
                if container.ExitCode == 0:
                    return

                msg = (
                    f"Сервис {service_name} завершился с кодом " f"{container.ExitCode}"
                )
                raise RuntimeError(msg)

        await asyncio.sleep(RETRY_SLEEP_SECONDS)

    msg = (
        f"Сервис {service_name} не завершился за {timeout_seconds} сек. "
        f"Ошибка: {last_error}"
    )
    raise RuntimeError(msg)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db_and_mocks(
    docker_compose_stack: tuple[DockerCompose, DockerCompose, DockerCompose],
) -> AsyncGenerator[LinkDTO, None]:
    """Инициализирует БД и моки после старта docker-compose."""
    _, migrations_compose, main_compose = docker_compose_stack

    link = GitHubLink(url="https://github.com/octocat/Hello-World")
    from_date = datetime(2026, 4, 19, 12, 0, tzinfo=UTC)

    link_dto = LinkDTO(link=link, tags=[], chat_id=123456)
    link_poll_state_dto = LinkPollStateDTO(
        link=link,
        last_updated_at=from_date,
        last_polled_at=from_date,
        next_poll_at=from_date + timedelta(seconds=10),
        polls_without_update=0,
    )

    await _wait_until_http_available(
        MOCK_TELEGRAM_STATUS_URL,
        RETRY_TIMEOUT_SECONDS,
    )
    await _wait_until_http_available(
        MOCK_GITHUB_STATUS_URL,
        RETRY_TIMEOUT_SECONDS,
    )

    try:
        migrations_compose.start()
        await _wait_until_service_exited_successfully(
            migrations_compose,
            service_name="migrations",
            timeout_seconds=RETRY_TIMEOUT_SECONDS,
        )

        await setup_telegram_mock(bot_token=BOT_TOKEN)
        await setup_github_mock(fromdate=from_date)
        await add_link(link_dto, link_poll_state_dto)

        main_compose.start()

        yield link_dto
    finally:
        with suppress(Exception):
            main_compose.stop()
        with suppress(Exception):
            migrations_compose.stop()
