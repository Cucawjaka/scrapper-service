import structlog
from dishka import Provider, Scope, provide

from config import GRPCServerCongig, HTTPClientsConfig, RestServerConfig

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
