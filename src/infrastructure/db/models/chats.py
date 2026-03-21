from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from infrastructure.db.models.subscriptions import SubscriptionModel


class ChatModel(Base):
    """Описание таблицы для хранения чатов."""

    __tablename__ = "chats"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    chat_id: Mapped[int] = mapped_column(unique=True, nullable=False)

    subscriptions: Mapped[list["SubscriptionModel"]] = relationship(
        back_populates="chat",
        uselist=True,
        lazy="selectin",
        passive_deletes=True,
        init=False,
    )
