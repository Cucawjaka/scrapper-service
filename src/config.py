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

    test_mode: bool = Field(default=True)
    grpc_server_mode: bool = Field(default=False)
    grpc_client_mode: bool = Field(default=False)
    access_type: Literal["ORM", "SQL", "IN_MEMORY"] = Field(default=...)


class RestServerConfig(BaseConfig):
    """Класс с конфигурацей для веб сервера."""

    rest_server_host: str = Field(default=...)
    rest_server_port: int = Field(default=...)


class GRPCServerCongig(BaseConfig):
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

    batch_size: int = Field(default=...)
    lease_time: timedelta = Field(default=timedelta())
    github_parallel_requests_limit: int = Field(default=10)
    stackoverflow_parallel_requests_limit: int = Field(default=10)
    base_poll_interval: timedelta = Field(default=timedelta(minutes=10))
    max_poll_interval: timedelta = Field(default=timedelta(hours=1))

    def model_post_init(self, __context: Any) -> None:  # noqa: ANN401
        """Рассчитывает время блокировки строк для одного воркера."""
        self.lease_time: timedelta = timedelta(seconds=self.batch_size * 2)
