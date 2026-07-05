import pytest
from confluent_kafka.admin import AdminClient

EXPECTED_TOPICS = {
    "link.processed-updates": 10,
    "link.processed-updates-dlq": 1,
    "link.raw-updates": 10,
    "link.raw-updates-dlq": 1,
}


@pytest.mark.kafka_test
def test_kafka_migrations(admin_client: AdminClient) -> None:
    """Проверяет корректное создание топиков в Kafka."""
    metadata = admin_client.list_topics(timeout=10)

    for topic_name, partitions_count in EXPECTED_TOPICS.items():
        assert topic_name in metadata.topics

        topic = metadata.topics[topic_name]

        assert topic.error is None
        assert len(topic.partitions) == partitions_count
