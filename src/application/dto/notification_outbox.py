from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NotificationOutboxDTO:
    """DTO для хранения outbox."""

    id: int
    payload: dict[str, str | list[int]]
    is_processed: bool
