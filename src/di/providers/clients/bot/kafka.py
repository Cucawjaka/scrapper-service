from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Annotated, cast

from confluent_kafka.aio import AIOProducer
from confluent_kafka.schema_registry import AsyncSchemaRegistryClient
from confluent_kafka.schema_registry.avro import AsyncAvroSerializer
from dishka import BaseScope, Component, FromComponent, Provider, Scope, provide
from dishka.entities.marker import BaseMarker

from application.interfaces.clients.bot import IBotClient
from config import KafkaConfig, NotifyBotConfig, SchemaRegistryConfig
from infrastructure.clients.bot.kafka import KafkaBotClient

KAFKA_NOTIFICATION_SCHEMA_PATH = (
    Path(__file__).resolve().parents[4]
    / "infrastructure"
    / "kafka"
    / "link_update.avsc"
)


class KafkaClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с клиентом kafka."""

    def __init__(
        self,
        scope: BaseScope | None = None,
        component: Component | None = None,
        when: BaseMarker | None = None,
    ) -> None:
        super().__init__(scope, component, when)

    @provide(scope=Scope.APP)
    async def producer(
        self,
        config: Annotated[KafkaConfig, FromComponent()],
    ) -> AsyncGenerator[AIOProducer, None]:
        """Создает продьюсер для работы с топиком уведомлений в кафке."""
        producer = AIOProducer(producer_conf=config.producer_config)

        try:
            yield producer
        finally:
            await producer.close()

    @provide(scope=Scope.APP)
    def kafka_notification_schema(self) -> str:
        """Читает из файла avro схему."""
        return KAFKA_NOTIFICATION_SCHEMA_PATH.read_text(encoding="utf-8")

    @provide(scope=Scope.APP)
    async def schema_registry_client(
        self,
        config: Annotated[SchemaRegistryConfig, FromComponent()],
    ) -> AsyncGenerator[AsyncSchemaRegistryClient, None]:
        """Создает клиента для обращений к schema registry."""
        async with AsyncSchemaRegistryClient(conf=config.client_config) as client:
            yield client

    @provide(scope=Scope.APP)
    async def serializer(
        self,
        schema_registry_client: AsyncSchemaRegistryClient,
        kafka_notification_schema: str,
    ) -> AsyncAvroSerializer:
        """Создает класс для сериализации сообщений в avro."""
        return cast(
            AsyncAvroSerializer,
            await AsyncAvroSerializer(
                schema_registry_client=schema_registry_client,
                schema_str=kafka_notification_schema,
            ),
        )

    @provide(scope=Scope.APP)
    def bot_client(
        self,
        notify_config: Annotated[NotifyBotConfig, FromComponent()],
        serializer: AsyncAvroSerializer,
        producer: AIOProducer,
    ) -> IBotClient:
        """Создает экземпляр KafkaBotClient."""
        return KafkaBotClient(
            serializer=serializer,
            producer=producer,
            topic_name=notify_config.kafka_notification_topic_name,
        )
