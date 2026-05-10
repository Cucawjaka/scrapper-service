import structlog
from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Path, Request, Response

from application.use_cases.chat_delete import ChatDeleteUseCase
from application.use_cases.chat_register import ChatRegisterUseCase
from infrastructure.rest_server.limiter.key_funcs import path_chat_key_func
from infrastructure.rest_server.limiter.limiter import (
    get_chat_router_rate_limit,
    limiter,
)
from infrastructure.schemas.schemas import ApiErrorResponse

logger = structlog.getLogger(__name__)

router = APIRouter(prefix="/tg-chat/{id}", tags=["tg"], route_class=DishkaRoute)


@router.post(
    "",
    status_code=200,
    response_description="Чат зарегистрирован",
    response_model=None,
    responses={
        400: {
            "model": ApiErrorResponse,
            "description": "Некорректные параметры запроса",
        },
        409: {"model": ApiErrorResponse, "description": "Чат уже существует"},
        429: {"description": "Превышен лимит запросов"},
    },
    summary="Зарегистрировать чат",
)
@limiter.limit(
    limit_value=get_chat_router_rate_limit,
    key_func=path_chat_key_func,
    override_defaults=False,
)
async def register_chat(
    request: Request,  # noqa: ARG001
    response: Response,  # noqa: ARG001
    use_case: FromDishka[ChatRegisterUseCase],
    id: int = Path(...),  # noqa: A002
) -> None:
    """Эндпоинт для регистрации чата.

    Args:
        request (Request): обьект запроса
        use_case (Annotated[ChatRegisterUseCase, Depends): use case для регистрации
            чата
        id (int): id чата в телеграм
        response (Response): обьект ответа

    """
    logger.info("Получен запрос на регистрацию чата", chat_id=id)

    await use_case.execute(chat_id=id)


@router.delete(
    "",
    status_code=200,
    response_description="Чат успешно удалён",
    response_model=None,
    responses={
        400: {
            "model": ApiErrorResponse,
            "description": "Некорректные параметры запроса",
        },
        404: {"model": ApiErrorResponse, "description": "Чат не существует"},
        429: {"description": "Превышен лимит запросов"},
    },
    summary="Удалить чат",
)
@limiter.limit(
    limit_value=get_chat_router_rate_limit,
    key_func=path_chat_key_func,
    override_defaults=False,
)
async def delete_chat(
    request: Request,  # noqa: ARG001
    response: Response,  # noqa: ARG001
    use_case: FromDishka[ChatDeleteUseCase],
    id: int = Path(...),  # noqa: A002
) -> None:
    """Эндпоинт для удаления чата.

    Args:
        request (Request): обьект запроса
        use_case (Annotated[ChatDeleteUseCase, Depends): use case для удаления
            чата
        id (int): id чата в телеграм
        response (Response): обьект ответа

    """
    logger.info("Получен запрос на удаление чата", chat_id=id)

    await use_case.execute(id)
