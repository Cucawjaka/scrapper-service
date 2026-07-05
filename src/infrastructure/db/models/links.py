from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from infrastructure.db.models.subscriptions import SubscriptionModel


class LinkModel(Base):
    """Описание таблицы для хранения ссылок и информации об их опросах."""

    __tablename__ = "links"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    url: Mapped[str] = mapped_column(unique=True, nullable=False)

    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        init=False,
    )
    last_polled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), init=False
    )
    next_poll_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    polls_without_update: Mapped[int] = mapped_column(nullable=False, default=0)
    processing_lease_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    subscriptions: Mapped[list["SubscriptionModel"]] = relationship(
        back_populates="link",
        uselist=True,
        lazy="selectin",
        passive_deletes=True,
        init=False,
    )
