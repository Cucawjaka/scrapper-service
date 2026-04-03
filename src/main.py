from typing import TYPE_CHECKING

import structlog
import uvicorn

from config import AppConfig, PollingConfig, RestServerConfig
from di.container import create_container
from infrastructure.polling_supervisor import PollingSupervisor
from infrastructure.rest_server.bootstrap import create_app
from infrastructure.runners.notify import NotifyRunner
from logger_config import configure_logging

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = structlog.getLogger(__name__)


def main() -> None:
    """Точка запуска приложения."""
    configure_logging()
    notify_runner = NotifyRunner()

    try:
        app_config = AppConfig()
        rest_server_config = RestServerConfig()
        polling_config = PollingConfig()
    except Exception as e:
        logger.exception("Ошибка при загрузке конфигурации", error=str(e))
        return

    else:
        polling_supervisor = PollingSupervisor(polling_config=polling_config)
        container = create_container(app_config=app_config)

    app: FastAPI = create_app(
        polling_supervisor=polling_supervisor,
        notify_runner=notify_runner,
        container=container,
        test_mode=app_config.test_mode,
        grpc_mode=app_config.grpc_server_mode,
    )

    uvicorn.run(
        app=app,
        host=rest_server_config.rest_server_host,
        port=rest_server_config.rest_server_port,
    )


if __name__ == "__main__":
    logger.info("Start server!")
    main()
