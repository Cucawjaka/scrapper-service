import logging

from confluent_kafka import KafkaException
from confluent_kafka.admin import AdminClient
from confluent_kafka.cimpl import NewTopic

from src.config import KafkaConfig, TopicsConfig

REGULAR_NUM_PARTITIONS = 10
DLQ_NUM_PARTITIONS = 1

REGULAR_RETENTION_MS = 24 * 60 * 60 * 1000
DLQ_RETENTION_MS = 31 * 24 * 60 * 60 * 1000

DLQ_SUFFIX = "-dlq"

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger().setLevel(logging.INFO)

logger = logging.getLogger(__name__)


def _build_topic(topic_name: str, replication_factor: int) -> NewTopic:
    is_dlq = topic_name.endswith(DLQ_SUFFIX)

    return NewTopic(
        topic=topic_name,
        num_partitions=DLQ_NUM_PARTITIONS if is_dlq else REGULAR_NUM_PARTITIONS,
        replication_factor=replication_factor,
        config={
            "cleanup.policy": "delete",
            "retention.ms": str(DLQ_RETENTION_MS if is_dlq else REGULAR_RETENTION_MS),
        },
    )


def create_notification_topics() -> None:
    """Создает топик в кафке для хранения уведомлений."""
    kafka_config = KafkaConfig()
    topics_config = TopicsConfig()

    admin = AdminClient(
        {
            "bootstrap.servers": kafka_config.kafka_bootstrap_servers,
            "client.id": "kafka-migrations",
        }
    )

    topics: dict[str, NewTopic] = {}

    metadata = admin.list_topics(timeout=10)

    for topic_name in topics_config.topics:
        if topic_name in metadata.topics:
            logger.info(f"Топик {topic_name} уже существует")
        else:
            topics[topic_name] = _build_topic(
                topic_name=topic_name,
                replication_factor=kafka_config.replication_factor,
            )

    if not topics:
        return
    futures = admin.create_topics(list(topics.values()))

    for name in topics:
        try:
            futures[name].result()
            logger.info(f"Топик {name} создан")
        except KafkaException as e:
            error = e.args[0]
            if error.name() == "TOPIC_ALREADY_EXISTS":
                continue

            logger.exception(f"Ошибка при создании топика {name}")
            raise


if __name__ == "__main__":
    create_notification_topics()
