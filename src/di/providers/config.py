import structlog
from dishka import Provider, Scope, provide

from config import (
    DatabaseConfig,
    GRPCServerCongig,
    HTTPClientsConfig,
    NotifyBotConfig,
    PollingConfig,
    RestServerConfig,
)

logger = structlog.getLogger(__name__)


class ConfigProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с конфигами."""

    @provide(scope=Scope.APP)
    def rest_server_config(self) -> RestServerConfig:
        """Создает и возвращает экземпляр конфигурации веб сервера.

        Returns
            RestServerConfig: объект с настройками веб сервера.

        """
        try:
            config = RestServerConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def grpc_server_config(self) -> GRPCServerCongig:
        """Создает и возвращает экземпляр конфигурации gRPC сервера.

        Returns
            GRPCServerCongig: объект с настройками gRPC сервера.

        """
        try:
            config = GRPCServerCongig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def rest_client_config(self) -> HTTPClientsConfig:
        """Создает и возвращает экземпляр конфигурации http клиентов.

        Returns
            HTTPClientsConfig: объект с настройками клиентов.

        """
        try:
            config = HTTPClientsConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def database_config(self) -> DatabaseConfig:
        """Создает и возвращает экземпляр конфигурации подключения к бд.

        Returns
            DatabaseConfig: объект с настройками клиентов.

        """
        try:
            config = DatabaseConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def polling_config(self) -> PollingConfig:
        """Создает и возвращает экземпляр конфигурации опроса ссылок.

        Returns
            PollingConfig: объект с настройками опроса ссылок.

        """
        try:
            config = PollingConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def notify_bot_config(self) -> NotifyBotConfig:
        """Создает и возвращает экземпляр конфигурации уведомлений бота.

        Returns
            NotifyBotConfig: объект с настройками уведомлений бота.

        """
        try:
            config = NotifyBotConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config
