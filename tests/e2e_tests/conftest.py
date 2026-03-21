# import os  # noqa: ERA001
import shutil
from collections.abc import Generator
from pathlib import Path

import docker
import httpx
import pytest
from testcontainers.core.container import DockerContainer
from testcontainers.core.image import DockerImage
from testcontainers.core.waiting_utils import wait_for_logs

ROOT_PATH = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session", autouse=True)
def ensure_docker_available() -> None:
    """Проверяет доступность демона."""
    # os.environ.setdefault(
    #     "DOCKER_HOST", "unix:///home/cucawjaka/.docker/desktop/docker.sock"  # noqa: E501, ERA001
    # )  # noqa: ERA001, RUF100
    # os.environ.setdefault("TESTCONTAINERS_RYUK_DISABLED", "true")  # noqa: ERA001

    docker_bin = shutil.which("docker")
    if docker_bin is None:
        pytest.skip("Docker CLI is not installed or not found in PATH")

    try:
        client = docker.from_env()
        client.ping()
    except Exception as e:  # noqa: BLE001
        print(f"DOCKER CHECK ERROR: {e!r}")
        pytest.skip(f"Docker daemon is unavailable: {e}")


@pytest.fixture(scope="session")
def image() -> Generator[DockerImage, None, None]:
    """Собирает образ."""
    with DockerImage(path=ROOT_PATH) as image:
        yield image


@pytest.fixture
def url(image: DockerImage) -> Generator[str, None, None]:
    """Запускает контейнер."""
    container = (
        DockerContainer(image=str(image))
        .with_exposed_ports(8001)
        .with_env("TEST_MODE", "true")
        .with_env("GRPC_SERVER_MODE", "false")
        .with_env("GRPC_CLIENT_MODE", "false")
        .with_env("REST_SERVER_HOST", "0.0.0.0")  # noqa: S104
        .with_env("REST_SERVER_PORT", "8001")
        .with_env("BOT_REST_BASE_URL", "http://127.0.0.1:8000/")
        .with_env("BOT_GRPC_ENDPOINT", "127.0.0.2:50050")
        .with_env("GITHUB_TOKEN", "secret")
        .with_env("STACKOVERFLOW_TOKEN", "secret")
        .with_env("ACCESS_TYPE", "IN_MEMORY")
        .with_env("BATCH_SIZE", "200")
    )

    container.start()

    try:
        wait_for_logs(container, "Uvicorn running", timeout=30)

        host = container.get_container_host_ip()
        port = container.get_exposed_port(8001)
        yield f"http://{host}:{port}"

    finally:
        container.stop()


@pytest.fixture
def client(url: str) -> Generator[httpx.Client, None, None]:
    """Создает HTTP клиент для тестов."""
    with httpx.Client(base_url=url) as client:
        yield client
