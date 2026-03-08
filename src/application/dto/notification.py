from dataclasses import dataclass, field
from datetime import datetime

from domain.links.abstract import AbstractLink


@dataclass(frozen=True, slots=True)
class LinkPollResultDTO:
    """DTO для хранения информации о результатах запроса по ссылке."""

    link: AbstractLink
    last_updated_at: datetime


@dataclass(frozen=True, slots=True)
class LinkNotifyDTO:
    """DTO для хранения информации об обновленной ссылке."""

    link_id: str
    url: str
    tg_chat_ids: list[int]
    description: str = field(default="Получено обновление по ссылке")
