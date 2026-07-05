import asyncio

import pytest
from pytest_mock import MockerFixture

from application.use_cases.link_poll import LinkPollUseCase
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


@pytest.mark.asyncio
async def test__run_executes_use_case_once(
    mocker: MockerFixture,
) -> None:
    """Проверяет, что _run получает use case из контейнера и вызывает execute."""
    runner = PollerRunner(interval_seconds=1)

    use_case = mocker.Mock(spec=LinkPollUseCase)
    use_case.execute = mocker.AsyncMock(
        side_effect=lambda current_time, context: runner._stop_event.set()  # noqa: ARG005
    )

    request_container = mocker.Mock()
    request_container.get = mocker.AsyncMock(return_value=use_case)

    container_cm = mocker.Mock()
    container_cm.__aenter__ = mocker.AsyncMock(return_value=request_container)
    container_cm.__aexit__ = mocker.AsyncMock(return_value=None)

    container = mocker.Mock(return_value=container_cm)

    mocker.patch(
        "infrastructure.runners.poller.uuid.uuid4",
        return_value="12345678-9012-3456-7890-123456789012",
    )

    await runner._run(container)

    request_container.get.assert_awaited_once_with(LinkPollUseCase)
    use_case.execute.assert_awaited_once()
