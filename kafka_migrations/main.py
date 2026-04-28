import logging

from confluent_kafka import KafkaException
from confluent_kafka.admin import AdminClient
from confluent_kafka.cimpl import NewTopic

from src.config import KafkaConfig, NotifyBotConfig

NUM_PARTITIONS = 10

RETENTION_MS = 24 * 60 * 60 * 1000

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger().setLevel(logging.INFO)

logger = logging.getLogger(__name__)


def create_notification_topics() -> None:
    """Создает топик в кафке для хранения уведомлений."""
    kafka_config = KafkaConfig()
    notify_config = NotifyBotConfig()

    admin = AdminClient(
        {
            "bootstrap.servers": kafka_config.kafka_bootstrap_servers,
            "client.id": "kafka-migrations",
        }
    )

    topic_name = notify_config.kafka_notification_topic_name
    dlq_topic_name = topic_name + "-dlq"

    topics: dict[str, NewTopic] = {}

    metadata = admin.list_topics(timeout=10)
    if topic_name in metadata.topics:
        logger.info(f"Топик {topic_name} уже существует")
    else:
        topics[topic_name] = NewTopic(
            topic=topic_name,
            num_partitions=NUM_PARTITIONS,
            replication_factor=kafka_config.replication_factor,
            config={
                "cleanup.policy": "delete",
                "retention.ms": str(RETENTION_MS),
            },
        )

    if dlq_topic_name in metadata.topics:
        logger.info(f"Топик {dlq_topic_name} уже существует")
    else:
        topics[dlq_topic_name] = NewTopic(
            topic=dlq_topic_name,
            num_partitions=1,
            replication_factor=kafka_config.replication_factor,
            config={
                "cleanup.policy": "delete",
                "retention.ms": str(RETENTION_MS * 31),
            },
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
