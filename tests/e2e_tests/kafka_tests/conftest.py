import time
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from confluent_kafka.admin import AdminClient
from confluent_kafka.aio import AIOConsumer, AIOProducer
from confluent_kafka.schema_registry import AsyncSchemaRegistryClient
from confluent_kafka.schema_registry.avro import (
    AsyncAvroDeserializer,
    AsyncAvroSerializer,
)
from testcontainers.core.container import DockerContainer
from testcontainers.core.image import DockerImage
from testcontainers.core.network import Network
from testcontainers.kafka import KafkaContainer

from application.interfaces.clients.bot import IBotClient
from config import KafkaConfig, NotifyBotConfig, SchemaRegistryConfig
from infrastructure.clients.bot.kafka import KafkaBotClient

ROOT_PATH = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="session")
def notify_config() -> NotifyBotConfig:
    """Конфиг с конфигурацией отправки уведомлений в бот."""
    return NotifyBotConfig(kafka_notification_topic_name="link.raw-updates")


@pytest.fixture(scope="session")
def network() -> Generator[Network, None, None]:
    """Создает сеть для контейнеров."""
    with Network() as network:
        yield network


@pytest.fixture(scope="session")
def kafka_config(network: Network) -> Generator[KafkaConfig, None, None]:
    """Запускает контейнер c кафкой."""
    container = (
        KafkaContainer(image="confluentinc/cp-kafka:7.6.0")
        .with_network(network=network)
        .with_network_aliases("kafka")
        .with_kraft()
        .with_env("KAFKA_DEFAULT_REPLICATION_FACTOR", "1")
        .with_env("KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR", "1")
        .with_env("KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS", "0")
    )

    container.start()

    try:
        bootstrap_servers = container.get_bootstrap_server()
        yield KafkaConfig(
            kafka_bootstrap_servers=bootstrap_servers, replication_factor=1
        )

    finally:
        container.stop()


@pytest.fixture(scope="session")
def migrations_image() -> Generator[DockerImage, None, None]:
    """Собирает образ контейнера для миграций."""
    with DockerImage(
        path=ROOT_PATH, dockerfile_path="Dockerfile.kafka.migrations"
    ) as image:
        yield image


@pytest.fixture(scope="session")
def apply_migrations(
    kafka_config: KafkaConfig,  # noqa: ARG001
    migrations_image: DockerImage,
    network: Network,
) -> Generator[None, None, None]:
    """Применяет миграции к кафке."""
    container = (
        DockerContainer(image=str(migrations_image))
        .with_network(network=network)
        .with_env("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
        .with_env(
            "TOPICS",
            '["link.processed-updates","link.processed-updates-dlq","link.raw-updates","link.raw-updates-dlq"]',
        )
    )

    container.start()

    try:
        result = container.get_wrapped_container().wait(timeout=60)
        if result["StatusCode"] != 0:
            msg = "Ошибка применения миграций"
            raise RuntimeError(msg)
        yield
    finally:
        container.stop()


@pytest.fixture(scope="session")
def schema_registry_config(
    network: Network,
    apply_migrations: None,  # noqa: ARG001
) -> Generator[SchemaRegistryConfig, None, None]:
    """Запускает контейнер cо schema registry."""
    container = (
        DockerContainer("confluentinc/cp-schema-registry:7.6.0")
        .with_network(network=network)
        .with_network_aliases("schema-registry")
        .with_env("SCHEMA_REGISTRY_HOST_NAME", "schema-registry")
        .with_env(
            "SCHEMA_REGISTRY_KAFKASTORE_BOOTSTRAP_SERVERS",
            "PLAINTEXT://kafka:9092",
        )
        .with_env("SCHEMA_REGISTRY_LISTENERS", f"http://0.0.0.0:{8081}")
        .with_exposed_ports(8081)
    )

    container.start()

    try:
        host = container.get_container_host_ip()
        mapped_port = container.get_exposed_port(8081)
        base_url = f"http://{host}:{mapped_port}"

        config = SchemaRegistryConfig(
            schema_registry_host=host, schema_registry_port=mapped_port
        )

        deadline = time.time() + 60
        last_error: Exception | None = None

        while time.time() < deadline:
            try:
                response = httpx.get(f"{base_url}/subjects", timeout=2.0)
                if response.status_code == 200:  # noqa: PLR2004
                    break
            except Exception as error:  # noqa: BLE001
                last_error = error

            time.sleep(1)
        else:
            msg = f"Контейнер с schema registry не запустился. Ошибка: {last_error}"
            raise RuntimeError(msg)

        yield config

    finally:
        container.stop()


@pytest_asyncio.fixture
async def producer(kafka_config: KafkaConfig) -> AsyncGenerator[AIOProducer, None]:
    """Создает продьюсер для работы с топиком уведомлений в кафке."""
    producer = AIOProducer(producer_conf=kafka_config.producer_config)

    try:
        yield producer
    finally:
        await producer.close()


@pytest.fixture
def kafka_notification_schema() -> str:
    """Читает из файла avro схему."""
    kafka_notification_schema_path = (
        Path(__file__).resolve().parents[3]
        / "src"
        / "infrastructure"
        / "kafka"
        / "link_update.avsc"
    )

    return kafka_notification_schema_path.read_text(encoding="utf-8")


@pytest_asyncio.fixture
async def schema_registry_client(
    schema_registry_config: SchemaRegistryConfig,
) -> AsyncGenerator[AsyncSchemaRegistryClient, None]:
    """Создает клиента для обращений к schema registry."""
    async with AsyncSchemaRegistryClient(
        conf=schema_registry_config.client_config
    ) as client:
        yield client


@pytest_asyncio.fixture
async def serializer(
    schema_registry_client: AsyncSchemaRegistryClient,
    kafka_notification_schema: str,
) -> AsyncAvroSerializer:
    """Создает класс для сериализации сообщений в avro."""
    return await AsyncAvroSerializer(
        schema_registry_client=schema_registry_client,  # type: ignore  # noqa: PGH003
        schema_str=kafka_notification_schema,  # type: ignore  # noqa: PGH003
    )


@pytest_asyncio.fixture
async def deserializer(
    schema_registry_client: AsyncSchemaRegistryClient,
) -> AsyncAvroDeserializer:
    """Создает класс для десериализации сообщений в avro."""
    return await AsyncAvroDeserializer(
        schema_registry_client=schema_registry_client,  # type: ignore  # noqa: PGH003
    )


@pytest.fixture
def bot_client(
    notify_config: NotifyBotConfig,
    serializer: AsyncAvroSerializer,
    producer: AIOProducer,
) -> IBotClient:
    """Создает экземпляр KafkaBotClient."""
    return KafkaBotClient(
        serializer=serializer,
        producer=producer,
        topic_name=notify_config.kafka_notification_topic_name,
    )


@pytest.fixture
def admin_client(
    kafka_config: KafkaConfig,
    apply_migrations: None,  # noqa: ARG001
) -> AdminClient:
    """Создает клиента для проверки миграций."""
    return AdminClient(
        {
            "bootstrap.servers": kafka_config.kafka_bootstrap_servers,
            "client.id": "kafka-test",
        }
    )


@pytest_asyncio.fixture
async def consumer(
    kafka_config: KafkaConfig,
    notify_config: NotifyBotConfig,
    apply_migrations: None,  # noqa: ARG001
) -> AsyncGenerator[AIOConsumer, None]:
    """Создает асинхронный consumer для проверки отправленных сообщений."""
    consumer = AIOConsumer(
        {
            "bootstrap.servers": kafka_config.kafka_bootstrap_servers,
            "group.id": "test-notification-consumer",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )

    await consumer.subscribe([notify_config.kafka_notification_topic_name])

    try:
        yield consumer
    finally:
        await consumer.close()
