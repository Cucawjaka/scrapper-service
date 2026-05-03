from typing import Annotated

import structlog
from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Header

from infrastructure.rest_server.handlers.interfaces import (
    IListLinksHandler,
    ITrackLinkHandler,
    IUntrackLinkHandler,
)
from infrastructure.schemas.schemas import (
    AddLinkRequest,
    ApiErrorResponse,
    LinkResponse,
    ListLinksResponse,
    RemoveLinkRequest,
)

logger = structlog.get_logger(__name__)


router = APIRouter(prefix="/links", tags=["links"], route_class=DishkaRoute)


@router.get(
    "",
    status_code=200,
    response_description="Ссылки успешно получены",
    response_model=ListLinksResponse,
    responses={
        400: {
            "model": ApiErrorResponse,
            "description": "Некорректные параметры запроса",
        },
        404: {"model": ApiErrorResponse, "description": "Чат не существует"},
    },
    summary="Получить все отслеживаемые ссылки",
)
async def get_tracked_links(
    tg_chat_id: Annotated[int, Header(..., alias="Tg-Chat-Id")],
    handler: FromDishka[IListLinksHandler],
) -> ListLinksResponse:
    """Эндпоинт для получения запроса на выдачу списка отслеживаемых ссылок.

    Args:
        handler (FromDishka[IListLinksHandler]): handler для обработки запроса
            с использованием кэша.
        tg_chat_id (Annotated[int, Header, optional): id чата в телеграм, от которого
            поступил запрос. Defaults to "Tg-Chat-Id")].

    Returns:
        ListLinksResponse: модель ответа API

    """
    logger.info("Запрос на получения списка ссылок получен", chat_id=tg_chat_id)

    return await handler.handle(chat_id=tg_chat_id)


@router.post(
    "",
    status_code=200,
    response_description="Ссылка успешно добавлена",
    response_model=LinkResponse,
    responses={
        400: {
            "model": ApiErrorResponse,
            "description": "Некорректные параметры запроса",
        },
        404: {"model": ApiErrorResponse, "description": "Чат не существует"},
        409: {"model": ApiErrorResponse, "description": "Ссылка уже отслеживается"},
    },
    summary="Добавить отслеживание ссылки",
)
async def track_link(
    tg_chat_id: Annotated[int, Header(..., alias="Tg-Chat-Id")],
    body: AddLinkRequest,
    handler: FromDishka[ITrackLinkHandler],
) -> LinkResponse:
    """Эндпоинт для получения запроса на регистрацию ссылки.

    Args:
        body (AddLinkRequest): тело запроса
        tg_chat_id (Annotated[int, Header, optional): id чата в телеграм, от которого
            поступил запрос на отслеживание ссылки.
        handler (ITrackLinkHandler): handler для обработки запроса
            с инвалидацией кэша.

    Returns:
        LinkResponse: модель ответа API

    """
    logger.info(
        "Получен запрос на отслеживание ссылки",
        chat_id=tg_chat_id,
        link=body.link,
    )

    return await handler.handle(chat_id=tg_chat_id, body=body)


@router.delete(
    "",
    status_code=200,
    response_description="Ссылка успешно убрана",
    response_model=LinkResponse,
    responses={
        400: {
            "model": ApiErrorResponse,
            "description": "Некорректные параметры запроса",
        },
        404: {
            "model": ApiErrorResponse,
            "description": "Чат не существует или ссылка не найдена",
        },
    },
    summary="Убрать отслеживание ссылки",
)
async def untrack_link(
    tg_chat_id: Annotated[int, Header(..., alias="Tg-Chat-Id")],
    body: RemoveLinkRequest,
    handler: FromDishka[IUntrackLinkHandler],
) -> LinkResponse:
    """Эндпоинт для получения запроса на регистрацию ссылки.

    Args:
        body (RemoveLinkRequest): тело запроса
        tg_chat_id (Annotated[int, Header, optional): id чата в телеграм, от которого
            поступил запрос на удаление ссылки. Defaults to "Tg-Chat-Id")].
        handler (IUntrackLinkHandler): handler для обработки запроса
            с инвалидацией кэша.

    Returns:
        LinkResponse: модель ответа API

    """
    logger.info(
        "Получен запрос на удаление ссылки",
        chat_id=tg_chat_id,
        link=body.link,
    )

    return await handler.handle(chat_id=tg_chat_id, body=body)
