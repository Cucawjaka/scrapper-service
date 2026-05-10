from fastapi import Request

from errors.infrastructure import ChatIdMissingError


def headers_chat_key_func(request: Request) -> str:
    """Считает ключ для ограничения запросов по chat_id пользователя из headers."""
    chat_id = request.headers.get("Tg-Chat-Id", None)

    if not chat_id:
        msg = "Chat id не может отсутствовать"
        raise ChatIdMissingError(msg=msg)

    return f"rate-limit:{{chat:{chat_id}}}"


def path_chat_key_func(request: Request) -> str:
    """Считает ключ для ограничения запросов по chat_id пользователя из path."""
    chat_id: str | None = request.path_params.get("id", None)

    if not chat_id:
        msg = "Chat id не может отсутствовать"
        raise ChatIdMissingError(msg=msg)

    return f"rate-limit:{{chat:{chat_id}}}"


def global_service_key_func(request: Request) -> str:  # noqa: ARG001
    """Считает общий ключ для ограничения всего сервиса."""
    return "rate-limit:{global:service}"
