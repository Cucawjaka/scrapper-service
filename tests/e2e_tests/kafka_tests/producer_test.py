import pytest
from confluent_kafka.aio import AIOConsumer
from confluent_kafka.schema_registry.avro import AsyncAvroDeserializer
from confluent_kafka.serialization import MessageField, SerializationContext

from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO
from infrastructure.clients.bot.kafka import KafkaBotClient


@pytest.mark.kafka_test
@pytest.mark.asyncio
async def test_send_link_update(
    bot_client: KafkaBotClient,
    consumer: AIOConsumer,
    deserializer: AsyncAvroDeserializer,
) -> None:
    """Проверяет отправку сообщения в кафку."""
    dto = NotifyEventDTO(
        event_id=1,
        link_id="1",
        url="http://example.com",
        author="test",
        tg_chat_ids=[1, 2],
        description="test",
    )
    context = RequestContextDTO(trace_id="12345678-9012-3456-7890-123456789012")

    await bot_client.send_link_update(notify_dto=dto, context=context)

    msg = await consumer.poll(5.0)

    assert msg is not None
    assert msg.error() is None
    assert msg.topic() == bot_client._topic_name

    deserialized_msg = await deserializer(
        msg.value(), SerializationContext(bot_client._topic_name, MessageField.VALUE)
    )

    assert isinstance(deserialized_msg, dict)

    assert deserialized_msg["event_id"] == dto.event_id
    assert deserialized_msg["id"] == dto.link_id
    assert deserialized_msg["url"] == dto.url
    assert deserialized_msg["description"] == dto.description
    assert deserialized_msg["tgChatIds"] == dto.tg_chat_ids
    assert deserialized_msg["author"] == dto.author
    assert deserialized_msg["trace_id"] == context.trace_id
