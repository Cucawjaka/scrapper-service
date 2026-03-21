from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from infrastructure.db.models.subscriptions import SubscriptionModel


class TagModel(Base):
    """Описание таблицы для хранения тегов."""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, init=False)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)

    subscriptions: Mapped[list["SubscriptionModel"]] = relationship(
        back_populates="tags",
        secondary="link_tags",
        passive_deletes=True,
        uselist=True,
        lazy="selectin",
        init=False,
    )
