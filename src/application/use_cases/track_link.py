import structlog

from application.dto.link import LinkDTO
from application.factories.poll_state_factory import LinkPollStateFactory
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.tag import ITagRepository
from application.interfaces.uow import IUnitOfWork
from application.services.link_validation import LinkValidationService
from errors.application import ChatDoesNotExistError

logger = structlog.getLogger(__name__)


class TrackLinkUseCase:
    """Use case для добавления ссылки в отслеживание."""

    def __init__(
        self,
        link_repository: ILinkRepository,
        chat_repository: IChatRepository,
        tag_repository: ITagRepository,
        link_validation_service: LinkValidationService,
        uow: IUnitOfWork,
        link_poll_state_factory: LinkPollStateFactory,
    ) -> None:
        self._link_repository = link_repository
        self._chat_repository = chat_repository
        self._tag_repository = tag_repository
        self._link_validation_service = link_validation_service
        self._uow = uow
        self._link_poll_state_factory = link_poll_state_factory

    async def execute(self, link: LinkDTO) -> None:
        """Добавляет ссылку в отслеживание.

        Args:
            link (LinkDTO): DTO с информацией о ссылке для отслеживания

        Raises:
            ChatDoesNotExistError: при попытке добавить ссылку для чата, который не
                существует
            LinkIsAlreadyTrackedError: при попытке добавить ссылку, которая уже
                отслеживается для чата
            IntegrationError: при ошибках интеграции с внешними сервисами
            LinkIsNotSupportedError: при попытке создания неподдерживаемой ссылки
            LinkIsIncorrectError: при некорректной ссылке

        """
        await self._link_validation_service.check_link(link.link)

        poll_state = self._link_poll_state_factory.default_poll_state(link=link.link)

        async with self._uow:
            if not await self._chat_repository.ensure_exists(chat_id=link.chat_id):
                msg = f"Чат с id {link.chat_id} не существует"
                raise ChatDoesNotExistError(msg=msg)

            await self._tag_repository.add_many(tags=link.tags)
            await self._link_repository.add(link=link, poll_state=poll_state)

        logger.info("Ссылка успешно добавлена в отслеживание", link=link.link)
