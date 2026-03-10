from typing import TYPE_CHECKING

import structlog
import uvicorn

from config import AppConfig, RestServerConfig
from di.container import create_container
from di.providers.grpc_clients import GRPCClientsProvider
from di.providers.rest_noop_clients import RestNoopClientsProvider
from infrastructure.poller_runner import PollerRunner
from infrastructure.rest_server.bootstrap import create_app
from logger_config import configure_logging

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = structlog.getLogger(__name__)


def main() -> None:
    """Точка запуска приложения."""
    configure_logging()

    container = create_container()
    polling_runner = PollerRunner()

    try:
        app_config = AppConfig()
        rest_server_config = RestServerConfig()
    except Exception as e:
        logger.exception("Ошибка при загрузке конфигурации", error=str(e))
        return

    app: FastAPI = create_app(
        polling_runner=polling_runner,
        container=container,
        test_mode=app_config.test_mode,
        grpc_mode=app_config.grpc_server_mode,
    )

    if app_config.test_mode:
        container = create_container(
            clients_provider=(
                RestNoopClientsProvider() if app_config.grpc_client_mode else None
            ),
        )
    elif app_config.grpc_client_mode:
        container = create_container(
            clients_provider=(
                GRPCClientsProvider() if app_config.grpc_client_mode else None
            ),
        )
    else:
        container = create_container()

    uvicorn.run(
        app=app,
        host=rest_server_config.rest_server_host,
        port=rest_server_config.rest_server_port,
    )


if __name__ == "__main__":
    logger.info("Start server!")
    main()
