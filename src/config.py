from pathlib import Path
from typing import ClassVar, Literal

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
    access_type: Literal["ORM", "SQL"]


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
    def db_url(self) -> str:
        """Формирует ссылку для подключения к бд."""
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password.get_secret_value()}@"
            f"{self.db_host}:{self.db_port}/{self.db_name}"
        )


class PollingConfig(BaseConfig):
    """Класс с конфигурацией для сервиса, который будет опрашивать ссылки."""

    batch_size: int = Field(default=...)
