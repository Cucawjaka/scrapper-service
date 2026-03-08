import structlog
from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Path

from application.use_cases.chat_delete import ChatDeleteUseCase
from application.use_cases.chat_register import ChatRegisterUseCase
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
    },
    summary="Зарегистрировать чат",
)
async def register_chat(
    use_case: FromDishka[ChatRegisterUseCase],
    id: int = Path(...),  # noqa: A002
) -> None:
    """Эндпоинт для регистрации чата.

    Args:
        use_case (Annotated[ChatRegisterUseCase, Depends): use case для регистрации
            чата
        id (int): id чата в телеграм.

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
    },
    summary="Удалить чат",
)
async def delete_chat(
    use_case: FromDishka[ChatDeleteUseCase],
    id: int = Path(...),  # noqa: A002
) -> None:
    """Эндпоинт для удаления чата.

    Args:
        use_case (Annotated[ChatDeleteUseCase, Depends): use case для удаления
            чата
        id (int): id чата в телеграм.

    """
    logger.info("Получен запрос на удаление чата", chat_id=id)

    await use_case.execute(id)
