from itertools import count

from application.dto.chat import ChatDTO
from application.dto.link import LinkPollStateDTO
from application.dto.notification_outbox import NotificationOutboxDTO
from domain.links.abstract import AbstractLink

chats: dict[int, ChatDTO] = {}
links: dict[str, AbstractLink] = {}

chat_to_links: dict[int, set[str]] = {}
link_to_chats: dict[str, set[int]] = {}
chat_and_link_to_tags: dict[tuple[int, str], set[str]] = {}

poll_state: dict[str, LinkPollStateDTO] = {}
registered_tags: set[str] = set()

outbox_messages: dict[int, NotificationOutboxDTO] = {}
outbox_message_id_seq = count(start=1)
