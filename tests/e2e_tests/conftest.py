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
        .with_env_file(ROOT_PATH / ".env.test")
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
