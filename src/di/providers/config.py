import structlog
from dishka import Provider, Scope, provide

from config import (
    BaseApiUrlsConfig,
    CacheConfig,
    CircuitBreakerConfig,
    DatabaseConfig,
    GRPCServerConfig,
    HTTPClientsConfig,
    KafkaConfig,
    MetricsConfig,
    NotifyBotConfig,
    PollingConfig,
    RestServerConfig,
    SchemaRegistryConfig,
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
    def grpc_server_config(self) -> GRPCServerConfig:
        """Создает и возвращает экземпляр конфигурации gRPC сервера.

        Returns
            GRPCServerConfig: объект с настройками gRPC сервера.

        """
        try:
            config = GRPCServerConfig()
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

    @provide(scope=Scope.APP)
    def kafka_config(self) -> KafkaConfig:
        """Создает и возвращает экземпляр конфигурации подключения к кафке.

        Returns
            KafkaConfig: объект с настройками подключения к кафке.

        """
        try:
            config = KafkaConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def schema_registry_config(self) -> SchemaRegistryConfig:
        """Создает и возвращает экземпляр конфигурации подключения к schema registry.

        Returns
            SchemaRegistryConfig: объект с настройками подключения к schema registry.

        """
        try:
            config = SchemaRegistryConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def base_api_urls_config(self) -> BaseApiUrlsConfig:
        """Создает и возвращает экземпляр, содержащий базовый url к поддерживаемым api.

        Returns
            BaseApiUrlsConfig: объект с настройками подключения к schema registry.

        """
        try:
            config = BaseApiUrlsConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def cache_config(self) -> CacheConfig:
        """Создает и возвращает экземпляр, содержащий настройки подключения к кэшу.

        Returns
            CacheConfig: объект с настройками подключения к valkey.

        """
        try:
            config = CacheConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def circuit_breaker_config(self) -> CircuitBreakerConfig:
        """Создает и возвращает экземпляр, содержащий настройки circuit breaker.

        Returns
            CircuitBreakerConfig: объект с настройками circuit breaker.

        """
        try:
            config = CircuitBreakerConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config

    @provide(scope=Scope.APP)
    def metrics_config(self) -> MetricsConfig:
        """Создает и возвращает экземпляр, содержащий настройки сбора метрик.

        Returns
            MetricsConfig: объект с настройками сбора метрик.

        """
        try:
            config = MetricsConfig()
        except Exception as e:
            logger.exception("Ошибка при загрузке конфигурации", error=str(e))
            raise
        return config
