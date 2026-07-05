import os
import signal
import time
from multiprocessing import get_context
from multiprocessing.context import SpawnProcess

import structlog

from config import PollingConfig
from infrastructure.polling_worker import poller_worker

logger = structlog.get_logger(__name__)


class PollingSupervisor:
    """Управляет жизненным циклом воркеров."""

    def __init__(self, polling_config: PollingConfig) -> None:
        self._workers_count = polling_config.workers
        self._shutdown_timeout_seconds = polling_config.worker_timeout
        self._context = get_context("spawn")
        self._processes: list[SpawnProcess] = []

    def start(self) -> None:
        """Запускает воркеров."""
        if any(process.is_alive() for process in self._processes):
            logger.warning("PollingSupervisor уже запущен")
            return

        self._processes.clear()

        try:
            for worker_id in range(self._workers_count):
                process = self._context.Process(
                    target=poller_worker,
                    kwargs={"worker_id": worker_id},
                    name=f"poller-worker-{worker_id}",
                    daemon=False,
                )
                process.start()
                self._processes.append(process)

                logger.info(
                    "Запущен polling воркер",
                    worker_id=worker_id,
                    pid=process.pid,
                )
        except Exception:
            logger.exception(
                "Ошибка при запуске polling воркеров, выполняется rollback"
            )
            self.stop()
            raise

    def stop(self) -> None:
        """Останавливает воркеров."""
        if not self._processes:
            return

        for process in self._alive_processes():
            self._send_sigterm(process)

        self._join_all(timeout_seconds=self._shutdown_timeout_seconds)

        for process in self._alive_processes():
            logger.warning("Воркер не завершился вовремя", pid=process.pid)
            try:
                process.kill()
            except ProcessLookupError:
                logger.info("Воркер уже завершен", pid=process.pid)

        self._join_all(timeout_seconds=self._shutdown_timeout_seconds)
        self._processes.clear()

    def _alive_processes(self) -> list[SpawnProcess]:
        return [process for process in self._processes if process.is_alive()]

    def _send_sigterm(self, process: SpawnProcess) -> None:
        if process.pid is None:
            return

        try:
            os.kill(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            logger.info("Воркер уже завершен", pid=process.pid)

    def _join_all(self, *, timeout_seconds: int) -> None:
        deadline = time.monotonic() + timeout_seconds

        for process in self._processes:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            process.join(timeout=remaining)
