from typing import Annotated

import structlog
from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Header
from pydantic import HttpUrl

from application.dto.link import LinkToDeleteDTO, LinkToSaveDTO
from application.factories.link import LinkFactory
from application.use_cases.list_links import ListLinksUseCase
from application.use_cases.track_link import TrackLinkUseCase
from application.use_cases.untrack_link import UntrackLinkUseCase
from infrastructure.schemas.schemas import (
    AddLinkRequest,
    ApiErrorResponse,
    LinkResponse,
    ListLinksResponse,
    RemoveLinkRequest,
)

logger = structlog.getLogger(__name__)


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
    use_case: FromDishka[ListLinksUseCase],
) -> ListLinksResponse:
    """Эндпоинт для получения запроса на выдачу списка отслеживаемых ссылок.

    Args:
        use_case (Annotated[ListLinksUseCase, Depends): use case для выдачи
            отслеживаемых ссылок
        tg_chat_id (Annotated[int, Header, optional): id чата в телеграм, от которого
            поступил запрос. Defaults to "Tg-Chat-Id")].

    Returns:
        ListLinksResponse: модель ответа API

    """
    logger.info("Запрос на получения списка ссылок получен", chat_id=tg_chat_id)

    links = await use_case.execute(chat_id=tg_chat_id)
    return ListLinksResponse(
        links=[
            LinkResponse(
                id=link.id,
                url=HttpUrl(link.url),
                tags=link.tags,
                filters=link.filters,
            )
            for link in links
        ],
        size=len(links),
    )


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
    use_case: FromDishka[TrackLinkUseCase],
    link_factory: FromDishka[LinkFactory],
) -> LinkResponse:
    """Эндпоинт для получения запроса на регистрацию ссылки.

    Args:
        body (AddLinkRequest): тело запроса
        use_case (Annotated[TrackLinkUseCase, Depends): use case для начала отслеживания
            ссылки.
        tg_chat_id (Annotated[int, Header, optional): id чата в телеграм, от которого
            поступил запрос на отслеживание ссылки. Defaults to "Tg-Chat-Id")].
        link_factory: фабрика для создания моделей ссылок

    Returns:
        LinkResponse: модель ответа API

    """
    logger.info(
        "Получен запрос на отслеживание ссылки",
        chat_id=tg_chat_id,
        link=body.link,
    )

    link = LinkToSaveDTO(
        link=link_factory.create(
            str_link=str(body.link), tags=body.tags, filters=body.filters
        ),
        chat_id=tg_chat_id,
    )

    await use_case.execute(link=link)

    return LinkResponse(
        id=link.link.id, url=body.link, tags=body.tags, filters=body.filters
    )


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
    use_case: FromDishka[UntrackLinkUseCase],
) -> LinkResponse:
    """Эндпоинт для получения запроса на регистрацию ссылки.

    Args:
        body (RemoveLinkRequest): тело запроса
        use_case (Annotated[TrackLinkUseCase, Depends): use case для удаления ссылки.
        tg_chat_id (Annotated[int, Header, optional): id чата в телеграм, от которого
            поступил запрос на удаление ссылки. Defaults to "Tg-Chat-Id")].
        link_factory: фабрика для создания моделей ссылок

    Returns:
        LinkResponse: модель ответа API

    """
    logger.info(
        "Получен запрос на удаление ссылки",
        chat_id=tg_chat_id,
        link=body.link,
    )

    deleted_link = await use_case.execute(
        link_delete_dto=LinkToDeleteDTO(url=str(body.link), chat_id=tg_chat_id)
    )

    return LinkResponse(
        id=deleted_link.id,
        url=body.link,
        tags=deleted_link.tags,
        filters=deleted_link.filters,
    )
