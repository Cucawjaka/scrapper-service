from confluent_kafka import KafkaException
from confluent_kafka.aio import AIOProducer
from confluent_kafka.schema_registry import SchemaRegistryError
from confluent_kafka.schema_registry.avro import AsyncAvroSerializer
from confluent_kafka.serialization import MessageField, SerializationContext

from application.dto.notification import NotifyEventDTO, NotifyEventPayload
from application.dto.request_context import RequestContextDTO
from errors.application import IntegrationError


class KafkaBotClient:
    """Клиент для работы с ботом через кафку."""

    def __init__(
        self, serializer: AsyncAvroSerializer, producer: AIOProducer, topic_name: str
    ) -> None:
        self._serializer = serializer
        self._producer = producer
        self._topic_name = topic_name

    async def send_link_update(
        self, notify_dto: NotifyEventDTO, context: RequestContextDTO
    ) -> None:
        """Отправляет информацию о получении уведомления по ссылке.

        Args:
            notify_dto (NotifyEventDTO): DTO с информацией об обновлении ссылки
            context (RequestContextDTO): DTO с контекстом запроса

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            value_dict: NotifyEventPayload = {
                "event_id": notify_dto.event_id,
                "id": notify_dto.link_id,
                "url": notify_dto.url,
                "description": notify_dto.description,
                "author": notify_dto.author,
                "tgChatIds": notify_dto.tg_chat_ids,
                "trace_id": context.trace_id,
            }

            try:
                value_bytes = await self._serializer(
                    value_dict,
                    SerializationContext(self._topic_name, MessageField.VALUE),
                )
            except (TypeError, ValueError) as e:
                msg = f"Ошибка сериализации, event_id = {notify_dto.event_id}"
                raise IntegrationError(msg) from e
            except SchemaRegistryError as e:
                msg = (
                    f"Ошибка работы с Schema Registry, event_id = {notify_dto.event_id}"
                )
                raise IntegrationError(msg) from e

            if value_bytes is None:
                msg = "В результате сериализации получен None"
                raise IntegrationError(msg)

            future_result = await self._producer.produce(
                topic=self._topic_name, value=value_bytes
            )
            await future_result
        except KafkaException as e:
            kafka_error = e.args[0]
            msg = (
                "Ошибка при отправке сообщения в кафку: "
                f"{kafka_error.code()} - {kafka_error.str()}"
            )
            raise IntegrationError(msg) from e
