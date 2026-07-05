from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.db.models.base import Base


class LinkTagsModel(Base):
    """Таблица связей подписок с тегами."""

    __tablename__ = "link_tags"

    tag_name: Mapped[str] = mapped_column(
        ForeignKey("tags.name", ondelete="CASCADE"), primary_key=True
    )
    subscription_id: Mapped[int] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="CASCADE"), primary_key=True
    )
