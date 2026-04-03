import asyncio

import pytest
from pytest_mock import MockerFixture

from infrastructure.runners.poller import PollerRunner


@pytest.mark.asyncio
async def test_start_does_not_create_second_task_if_running(
    mocker: MockerFixture,
) -> None:
    """Проверяет, что start не перезапускает уже активную задачу."""
    runner = PollerRunner(interval_seconds=1)
    use_case = mocker.Mock()

    runner._task = mocker.Mock()
    runner._task.done.return_value = False

    create_task_mock = mocker.patch("infrastructure.runners.poller.asyncio.create_task")

    runner.start(use_case)

    create_task_mock.assert_not_called()


@pytest.mark.asyncio
async def test_stop_without_task() -> None:
    """Проверяет корректное завершение stop без активной задачи."""
    runner = PollerRunner(interval_seconds=1)

    await runner.stop()

    assert runner._task is None


@pytest.mark.asyncio
async def test_stop_with_task() -> None:
    """Проверяет остановку и очистку фоновой задачи."""
    runner = PollerRunner(interval_seconds=1)
    task = asyncio.create_task(asyncio.sleep(10))
    runner._task = task

    await runner.stop()

    assert task.cancelled()
    assert runner._task is None
