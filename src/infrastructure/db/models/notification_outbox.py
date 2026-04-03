from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.db.models.base import Base


class NotificationOutboxModel(Base):
    """Описание таблицы для реализации outbox паттерна для отправки уведомлений."""

    __tablename__ = "notifications_outbox"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, init=False)
    payload: Mapped[dict[str, str | list[int]]] = mapped_column(JSONB, nullable=False)
    is_processed: Mapped[bool] = mapped_column(nullable=False, default=False)
