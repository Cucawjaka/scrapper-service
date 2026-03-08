from pathlib import Path
from typing import ClassVar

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
    grpc_client_mode: bool = Field(default=False)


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
