import math
from datetime import timedelta
from pathlib import Path
from typing import Any, ClassVar, Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


class BaseConfig(BaseSettings):
    """Класс с базовыми настройками для конфигурации."""

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=ENV_PATH, env_file_encoding="utf-8", extra="ignore"
    )


class AppConfig(BaseConfig):
    """Класс с конфигурацией для приложения."""

    test_mode: bool = Field(default=False)
    grpc_server_mode: bool = Field(default=False)
    monitoring_model: Literal["PULL", "PUSH"] = Field(default="PULL")
    db_access_type: Literal["ORM", "SQL", "IN_MEMORY"] = Field(default="IN_MEMORY")
    bot_access_type: Literal["REST", "MESSAGE_QUEUE", "GRPC"] = Field(default="REST")
    bot_fallback_access_type: Literal["REST", "MESSAGE_QUEUE", "GRPC"] = Field(
        default="MESSAGE_QUEUE"
    )
    cache_mode: bool = Field(default=False)
    limiter_mode: bool = Field(default=False)


class RestServerConfig(BaseConfig):
    """Класс с конфигурацей для веб сервера."""

    rest_server_host: str = Field(default=...)
    rest_server_port: int = Field(default=...)

    chat_router_rate_limit: str = Field(default="5/minute")
    link_router_rate_limit: str = Field(default="60/minute")
    global_service_limit: str = Field(default="500/second")

    metrics_port: int = Field(default=8011)


class GRPCServerConfig(BaseConfig):
    """Класс с конфигурацией для gRPC сервера."""

    grpc_server_endpoint: str = Field(default=...)


class HTTPClientsConfig(BaseConfig):
    """Класс с конфигурацией для http клиентов."""

    bot_rest_base_url: str = Field(default=...)
    bot_grpc_endpoint: str = Field(default=...)

    github_token: SecretStr = Field(default=...)
    stackoverflow_token: SecretStr = Field(default=...)


class DatabaseConfig(BaseConfig):
    """Класс с конфигурацией подключения к бд."""

    db_host: str = Field(default=...)
    db_port: int = Field(default=...)
    db_name: str = Field(default=...)
    db_user: str = Field(default=...)
    db_password: SecretStr = Field(default=...)

    @property
    def sqlalchemy_url(self) -> str:
        """Формирует ссылку для подключения к бд через sqlalchemy."""
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password.get_secret_value()}@"
            f"{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def asyncpg_url(self) -> str:
        """Формирует ссылку для подключения к бд через драйвер asyncpg."""
        return (
            f"postgresql://{self.db_user}:{self.db_password.get_secret_value()}@"
            f"{self.db_host}:{self.db_port}/{self.db_name}"
        )


class PollingConfig(BaseConfig):
    """Класс с конфигурацией для сервиса, который будет опрашивать ссылки."""

    batch_size: int = Field(default=10, ge=1)
    lease_time: timedelta = Field(default=timedelta())
    github_parallel_requests_limit: int = Field(default=10, ge=1)
    stackoverflow_parallel_requests_limit: int = Field(default=10, ge=1)
    base_poll_interval: timedelta = Field(default=timedelta(minutes=10))
    max_poll_interval: timedelta = Field(default=timedelta(hours=1))

    external_api_timeout_seconds: float = Field(default=5.0)

    workers: int = Field(default=1, ge=1)
    worker_timeout: int = Field(default=60, ge=1)

    external_api_retry_attempts: int = Field(default=3, ge=1)
    retryable_status_codes: frozenset[int] = Field(default=frozenset({500, 429}))
    wait_interval: float = Field(default=2.0, gt=0)
    max_interval: float = Field(default=5, gt=0)
    wait_strategy: Literal["EXPONENTIAL", "CONSTANT"] = Field(default="CONSTANT")

    def model_post_init(self, __context: Any) -> None:  # noqa: ANN401
        """Рассчитывает время блокировки строк для одного воркера."""
        self.lease_time: timedelta = timedelta(seconds=self.batch_size * 2)

        safety_factor = 3
        max_requests_per_link = 3

        parallelism = min(
            self.batch_size,
            self.github_parallel_requests_limit,
            self.stackoverflow_parallel_requests_limit,
        )

        waves = math.ceil(self.batch_size * max_requests_per_link / parallelism)

        attempt_time = (
            self.external_api_retry_attempts * self.external_api_timeout_seconds
        )
        retry_waits_count = self.external_api_retry_attempts - 1

        if self.wait_strategy == "EXPONENTIAL":
            retry_waits_time = sum(
                min(self.max_interval, self.wait_interval * (2**attempt_index))
                for attempt_index in range(retry_waits_count)
            )
        else:
            retry_waits_time = retry_waits_count * self.wait_interval

        request_time = attempt_time + retry_waits_time

        self.lease_time = timedelta(seconds=waves * request_time * safety_factor)


class NotifyBotConfig(BaseConfig):
    """Класс с конфигурацией для процесса отправки уведомления боту."""

    notify_bot_batch_size: int = Field(default=30)
    kafka_notification_topic_name: str = Field(default="notification")


class KafkaConfig(BaseConfig):
    """Класс с конфигурацией для подключения к кафке."""

    kafka_bootstrap_servers: str = Field(default=...)
    replication_factor: int = Field(default=1)

    @property
    def producer_config(self) -> dict[str, str | bool]:
        """Конфиг для подключения продьюсера к кафке."""
        return {
            "bootstrap.servers": self.kafka_bootstrap_servers,
            "acks": "all",
            "enable.idempotence": True,
            "client.id": "scrapper-service",
        }


class SchemaRegistryConfig(BaseConfig):
    """Класс с конфигурацией для подключения к schema registry."""

    schema_registry_host: str = Field(default=...)
    schema_registry_port: int = Field(default=...)

    @property
    def client_config(self) -> dict[str, str]:
        """Конфиг для подключения к schema registry."""
        return {
            "url": f"http://{self.schema_registry_host}:{self.schema_registry_port}",
        }


class BaseApiUrlsConfig(BaseConfig):
    """Класс, содержащий базовый url к поддерживаемым api."""

    base_stackoverflow_api_url: str = Field(default="https://api.stackexchange.com/2.3")
    base_github_api_url: str = Field(default="https://api.github.com")


class CacheConfig(BaseConfig):
    """Класс с конфигурацией для кэша."""

    valkey_cluster_nodes: str = Field(default="valkey1:6379")
    valkey_password: SecretStr = Field(default=...)
    valkey_request_timeout_ms: int = Field(default=500, ge=1)
    valkey_list_links_ttl_seconds: int = Field(default=3600, ge=1)

    @property
    def node_addresses(self) -> list[tuple[str, int]]:
        """Возвращает список адресов узлов кэша."""
        result: list[tuple[str, int]] = []

        for raw_node in self.valkey_cluster_nodes.split(","):
            host, port = raw_node.strip().split(":", 1)
            result.append((host, int(port)))

        return result


class CircuitBreakerConfig(BaseConfig):
    """Класс с конфигурацией для circuit breaker."""

    failure_rate_threshold: int = Field(default=100)
    sliding_window_size_seconds: int = Field(default=10)
    wait_duration_in_open_state: int = Field(default=1)
    wait_duration_in_half_open_state: int = Field(default=1)


class TopicsConfig(BaseConfig):
    """Класс с настройками миграций в кафке."""

    topics: list[str] = Field(default=...)


class MetricsConfig(BaseConfig):
    """Класс с настройками сбора метрик."""

    links_on_track_metrics_update_interval_s: int = Field(default=60)
    pushgateway_url: str = Field(default="http://pushgateway:9091")
    job: str = Field(default="scrapper-service")
    push_metrics_interval_s: int = Field(default=60)
