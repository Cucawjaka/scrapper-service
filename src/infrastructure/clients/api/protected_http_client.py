import asyncio
from typing import TYPE_CHECKING, Any, Literal

import httpx
import structlog
from aiomisc import CircuitBreaker, CircuitBroken
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_fixed,
    wait_random_exponential,
)

from config import PollingConfig
from errors.application import IntegrationError
from errors.infrastructure import RetryableHTTPError

if TYPE_CHECKING:
    from tenacity.wait import wait_base

logger = structlog.get_logger(__name__)


class ProtectedHTTPClient:
    """Клиент для выполнения http запросов с retry."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        config: PollingConfig,
        circuit_breaker: CircuitBreaker,
        semaphore: asyncio.Semaphore,
    ) -> None:
        self._client = client
        self._retryable_status_codes = config.retryable_status_codes
        self._circuit_breaker = circuit_breaker
        self._semaphore = semaphore

        if config.wait_strategy == "EXPONENTIAL":
            wait: wait_base = wait_random_exponential(
                multiplier=config.wait_interval,
                max=config.max_interval,
            )
        else:
            wait = wait_fixed(config.wait_interval)

        self._retrying = AsyncRetrying(
            reraise=True,
            wait=wait,
            retry=retry_if_exception_type(RetryableHTTPError),
            stop=stop_after_attempt(config.external_api_retry_attempts),
        )

    async def send_request(
        self,
        method: Literal["GET", "POST", "PUT", "DELETE"],
        path: str,
        headers: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Отправляет защищенный запрос к внешнему ресурсу.

        Args:
            method (Literal["GET", "POST", "PUT", "DELETE"]): метод запроса
            path (str): путь к ресурсу
            headers (dict[str, str] | None): заголовки запроса
            payload (dict[str, Any] | None): тело запроса
            params (dict[str, Any] | None): параметры запроса

        Raises:
            RetryableHTTPError: исключение, при котором выполняется повторный запрос

        Returns:
            httpx.Response: обьект результата запроса

        """
        try:
            with self._circuit_breaker.context():
                return await self._send_retryable_request(
                    method=method,
                    path=path,
                    headers=headers,
                    payload=payload,
                    params=params,
                )
        except CircuitBroken as e:
            msg = "Circuit breaker открыт"
            raise IntegrationError(msg) from e

    async def _send_retryable_request(
        self,
        method: Literal["GET", "POST", "PUT", "DELETE"],
        path: str,
        headers: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        async for attempt in self._retrying:
            with attempt:
                return await self._attempt(
                    method=method,
                    path=path,
                    headers=headers,
                    payload=payload,
                    params=params,
                )

        msg = "Превышено количество попыток."
        raise RetryableHTTPError(msg=msg)

    async def _attempt(
        self,
        method: Literal["GET", "POST", "PUT", "DELETE"],
        path: str,
        headers: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        try:
            async with self._semaphore:
                response = await self._client.request(
                    method=method,
                    url=path,
                    headers=headers,
                    json=payload,
                    params=params,
                )
        except httpx.TimeoutException as e:
            logger.info("Неудачный запрос к API github.com", path=path, error=str(e))

            msg = "Превышено время ожидания ответа от API github.com"
            raise RetryableHTTPError(msg) from e
        except httpx.RequestError as e:
            logger.info("Неудачный запрос к API github.com", path=path, error=str(e))

            msg = f"Ошибка при отправке запроса к API github.com: {e}"
            raise RetryableHTTPError(msg=msg) from e

        if response.status_code in self._retryable_status_codes:
            msg = f"Retryable HTTP статус код: {response.status_code}"
            raise RetryableHTTPError(msg)

        return response
