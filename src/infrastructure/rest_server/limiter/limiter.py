from slowapi import Limiter

from config import RestServerConfig
from infrastructure.rest_server.limiter.key_funcs import global_service_key_func

_chat_router_rate_limit: str | None = None
_link_router_rate_limit: str | None = None
_global_service_limit: str | None = None


def setup_rate_limits(config: RestServerConfig) -> None:
    """Устанавливает значение лимитов."""
    global _chat_router_rate_limit, _link_router_rate_limit, _global_service_limit  # noqa: PLW0603

    _chat_router_rate_limit = config.chat_router_rate_limit
    _link_router_rate_limit = config.link_router_rate_limit
    _global_service_limit = config.global_service_limit


def get_chat_router_rate_limit() -> str:
    """Возвращает значение лимита для роутера чатов."""
    return _chat_router_rate_limit or "5/minute"


def get_link_router_rate_limit() -> str:
    """Возвращает значение лимита для роутера ссылок."""
    return _link_router_rate_limit or "60/minute"


def get_global_service_limit() -> str:
    """Возвращает значение глобального лимита сервиса."""
    return _global_service_limit or "500/second"


limiter = Limiter(
    key_func=global_service_key_func, default_limits=[get_global_service_limit]
)
