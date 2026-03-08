from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class ChatDTO:
    """DTO для представления чата с пользователем."""

    id: str
    chat_id: int
