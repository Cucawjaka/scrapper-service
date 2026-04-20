import pytest
from confluent_kafka.admin import AdminClient

from config import NotifyBotConfig


@pytest.mark.kafka_test
def test_kafka_migrations(
    admin_client: AdminClient, notify_config: NotifyBotConfig
) -> None:
    """Проверяет корректное создание топиков в Kafka."""
    topic_name = notify_config.kafka_notification_topic_name
    dlq_topic_name = f"{topic_name}-dlq"

    metadata = admin_client.list_topics(timeout=10)

    topic = metadata.topics[topic_name]
    dlq_topic = metadata.topics[dlq_topic_name]

    assert topic_name in metadata.topics
    assert dlq_topic_name in metadata.topics

    assert topic.error is None
    assert dlq_topic.error is None

    assert len(topic.partitions) == 10  # noqa: PLR2004
    assert len(dlq_topic.partitions) == 1
