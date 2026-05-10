import asyncio
from contextlib import suppress

import pytest
from aiomisc import CircuitBreaker
from aiomisc.circuit_breaker import CircuitBreakerStates
from pytest_mock import AsyncMockType, MockerFixture, MockType

from errors.application import IntegrationError
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient


@pytest.mark.asyncio
async def test_5xx_retry(
    mocker: MockerFixture,
    protected_client: ProtectedHTTPClient,
    mock_httpx_client: AsyncMockType,
) -> None:
    """Проверяет несколько попыток выполнения запроса в случае 5xx кода ответа."""
    response_5xx_mock = mocker.Mock()
    response_5xx_mock.status_code = 500

    response_2xx_code = mocker.Mock()
    response_2xx_code.status_code = 200

    mock_httpx_client.request.side_effect = [
        response_5xx_mock,
        response_5xx_mock,
        response_2xx_code,
    ]

    spy = mocker.spy(protected_client, "_attempt")
    await protected_client._send_retryable_request(method="GET", path="http://test.com")

    assert spy.await_args_list == [
        mocker.call(
            method="GET",
            path="http://test.com",
            headers=None,
            payload=None,
            params=None,
        ),
        mocker.call(
            method="GET",
            path="http://test.com",
            headers=None,
            payload=None,
            params=None,
        ),
        mocker.call(
            method="GET",
            path="http://test.com",
            headers=None,
            payload=None,
            params=None,
        ),
    ]


@pytest.mark.asyncio
async def test_4xx_without_retry(
    mocker: MockerFixture,
    protected_client: ProtectedHTTPClient,
    mock_httpx_client: AsyncMockType,
) -> None:
    """Проверяет отсутствие попыток выполнения запроса в случае 4xx кода ответа."""
    response_5xx_mock = mocker.Mock()
    response_5xx_mock.status_code = 400

    mock_httpx_client.request.side_effect = [response_5xx_mock]

    spy = mocker.spy(protected_client, "_attempt")
    response = await protected_client._send_retryable_request(
        method="GET", path="http://test.com"
    )

    assert spy.await_args_list == [
        mocker.call(
            method="GET",
            path="http://test.com",
            headers=None,
            payload=None,
            params=None,
        )
    ]
    assert response.status_code == 400  # noqa: PLR2004


@pytest.mark.asyncio
async def test_retry_constant_interval(
    mocker: MockerFixture,
    protected_client: ProtectedHTTPClient,
    mock_httpx_client: AsyncMockType,
) -> None:
    """Проверяет константную задержку между попытками."""
    response_5xx_mock = mocker.Mock()
    response_5xx_mock.status_code = 500

    response_2xx_code = mocker.Mock()
    response_2xx_code.status_code = 200

    mock_httpx_client.request.side_effect = [
        response_5xx_mock,
        response_5xx_mock,
        response_2xx_code,
    ]

    sleep_mock = mocker.AsyncMock()
    protected_client._retrying.sleep = sleep_mock

    await protected_client._send_retryable_request(method="GET", path="http://test.com")

    delays = [call.args[0] for call in sleep_mock.await_args_list]

    assert delays == [
        pytest.approx(0.1),
        pytest.approx(0.1),
    ]


@pytest.mark.asyncio
async def test_retry_exponential_interval(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    semaphore: asyncio.Semaphore,
    mock_circuit_breaker: MockType,
) -> None:
    """Проверяет экспоненциальную задержку между попытками."""
    config = mocker.Mock()

    config.retryable_status_codes = frozenset({500})
    config.wait_strategy = "EXPONENTIAL"
    config.wait_interval = 0.1
    config.max_interval = 0.6
    config.external_api_retry_attempts = 5

    protected_client = ProtectedHTTPClient(
        client=mock_httpx_client,
        config=config,
        circuit_breaker=mock_circuit_breaker,
        semaphore=semaphore,
    )

    response_5xx_mock = mocker.Mock()
    response_5xx_mock.status_code = 500

    response_2xx_code = mocker.Mock()
    response_2xx_code.status_code = 200

    mock_httpx_client.request.side_effect = [
        response_5xx_mock,
        response_5xx_mock,
        response_5xx_mock,
        response_5xx_mock,
        response_2xx_code,
    ]

    sleep_mock = mocker.AsyncMock()
    protected_client._retrying.sleep = sleep_mock

    await protected_client._send_retryable_request(method="GET", path="http://test.com")

    delays = [float(call.args[0]) for call in sleep_mock.await_args_list]

    assert 0 <= delays[0] <= 0.1  # noqa: PLR2004
    assert 0 <= delays[1] <= 0.2  # noqa: PLR2004
    assert 0 <= delays[2] <= 0.4  # noqa: PLR2004
    assert 0 <= delays[3] <= 0.6  # noqa: PLR2004


@pytest.mark.asyncio
async def test_circuit_breaker_opening(
    mocker: MockerFixture,
    protected_client_with_circuit_breaker: ProtectedHTTPClient,
    mock_httpx_client: AsyncMockType,
    circuit_breaker: CircuitBreaker,
) -> None:
    """Проверяет открытие circuit breaker при большом количестве ощибок."""
    mocker.patch.object(CircuitBreaker, "BUCKET_COUNT", 1)

    response_5xx_mock = mocker.Mock()
    response_5xx_mock.status_code = 500

    mock_httpx_client.request.return_value = response_5xx_mock

    for _ in range(3):
        with suppress(RetryableHTTPError, IntegrationError):
            await protected_client_with_circuit_breaker.send_request(
                method="GET",
                path="/test",
            )

    assert circuit_breaker.state == CircuitBreakerStates.BROKEN

    with pytest.raises(IntegrationError):
        await protected_client_with_circuit_breaker.send_request(
            method="GET", path="/test"
        )


@pytest.mark.asyncio
async def test_circuit_breaker_closing(
    mocker: MockerFixture,
    protected_client_with_circuit_breaker: ProtectedHTTPClient,
    mock_httpx_client: AsyncMockType,
    circuit_breaker: CircuitBreaker,
) -> None:
    """Проверяет переход Circuit Breaker из HALF-OPEN в CLOSED."""
    mocker.patch.object(CircuitBreaker, "BUCKET_COUNT", 1)
    mocker.patch("aiomisc.circuit_breaker.random", return_value=0.0)

    response_5xx_mock = mocker.Mock()
    response_5xx_mock.status_code = 500

    response_2xx_mock = mocker.Mock()
    response_2xx_mock.status_code = 200

    mock_httpx_client.request.return_value = response_5xx_mock

    for _ in range(3):
        with suppress(RetryableHTTPError, IntegrationError):
            await protected_client_with_circuit_breaker.send_request(
                method="GET",
                path="/test",
            )

    await asyncio.sleep(0.1)

    mock_httpx_client.request.return_value = response_2xx_mock

    await protected_client_with_circuit_breaker.send_request(
        method="GET",
        path="/test",
    )

    await asyncio.sleep(0.1)

    await protected_client_with_circuit_breaker.send_request(
        method="GET",
        path="/test",
    )

    assert circuit_breaker.state == CircuitBreakerStates.PASSING


@pytest.mark.asyncio
async def test_circuit_breaker_in_half_open_state(
    mocker: MockerFixture,
    protected_client_with_circuit_breaker: ProtectedHTTPClient,
    mock_httpx_client: AsyncMockType,
    circuit_breaker: CircuitBreaker,
) -> None:
    """Проверяет переход Circuit Breaker из HALF-OPEN в OPEN."""
    mocker.patch.object(CircuitBreaker, "BUCKET_COUNT", 1)
    mocker.patch("aiomisc.circuit_breaker.random", return_value=0.0)

    response_5xx_mock = mocker.Mock()
    response_5xx_mock.status_code = 500

    mock_httpx_client.request.return_value = response_5xx_mock

    for _ in range(3):
        with suppress(RetryableHTTPError, IntegrationError):
            await protected_client_with_circuit_breaker.send_request(
                method="GET",
                path="/test",
            )

    await asyncio.sleep(0.1)

    with suppress(RetryableHTTPError, IntegrationError):
        await protected_client_with_circuit_breaker.send_request(
            method="GET",
            path="/test",
        )

    await asyncio.sleep(0.1)

    with pytest.raises(IntegrationError):
        await protected_client_with_circuit_breaker.send_request(
            method="GET",
            path="/test",
        )

    assert circuit_breaker.state == CircuitBreakerStates.BROKEN
