import asyncio
import contextlib
import signal

import structlog

from config import AppConfig
from di.container import create_container
from infrastructure.runners.poller import PollerRunner
from logger_config import configure_logging

logger = structlog.get_logger(__name__)


def poller_worker(*, worker_id: int) -> None:
    """Точка входа воркера."""
    configure_logging()
    asyncio.run(_run_worker(worker_id=worker_id))


async def _run_worker(worker_id: int) -> None:
    structlog.contextvars.bind_contextvars(worker_id=worker_id)

    app_config = AppConfig()
    container = create_container(app_config=app_config)

    runner = PollerRunner()

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    def on_sigterm() -> None:
        stop_event.set()

    try:
        loop.add_signal_handler(signal.SIGTERM, on_sigterm)
    except NotImplementedError:
        signal.signal(signal.SIGTERM, lambda *_: on_sigterm())

    logger.info("Polling воркер запущен", worker_id=worker_id)

    try:
        runner.start(container)
        await stop_event.wait()
    finally:
        with contextlib.suppress(NotImplementedError):
            loop.remove_signal_handler(signal.SIGTERM)

        await runner.stop()
        await container.close()
        logger.info("Polling воркер остановлен", worker_id=worker_id)
