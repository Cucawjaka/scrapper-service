from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from infrastructure.db.models.chats import ChatModel
    from infrastructure.db.models.links import LinkModel
    from infrastructure.db.models.tags import TagModel


class SubscriptionModel(Base):
    """Таблица подписок пользователей на ссылки."""

    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, init=False)
    chat_id: Mapped[int] = mapped_column(
        ForeignKey("chats.chat_id", ondelete="CASCADE"), nullable=False
    )
    link_url: Mapped[str] = mapped_column(
        ForeignKey("links.url", ondelete="CASCADE"), nullable=False
    )

    tags: Mapped[list["TagModel"]] = relationship(
        back_populates="subscriptions",
        secondary="link_tags",
        passive_deletes=True,
        uselist=True,
        lazy="selectin",
        init=False,
    )
    chat: Mapped["ChatModel"] = relationship(
        back_populates="subscriptions", lazy="selectin", init=False
    )
    link: Mapped["LinkModel"] = relationship(
        back_populates="subscriptions", lazy="selectin", init=False
    )
