from errors.program_error import ProgramError


class ApplicationError(ProgramError):
    """Базовое исключение для ошибок, возникающих в слое приложения."""


class ChatIsAlreadyRegisterError(ApplicationError):
    """Исключение, возникающее при попытке создать чат, который уже существует."""


class ChatDoesNotExistError(ApplicationError):
    """Исключение, возникающее при попытке взаимодействия с несуществующим чатом."""


class LinkDoesNotExistError(ApplicationError):
    """Исключение, возникающее при попытке взаимодействия с несуществующей ссылкой."""


class LinkIsAlreadyTrackedError(ApplicationError):
    """Исключение, возникающее при попытке добавить уже отслеживаемую ссылку."""


class IntegrationError(ApplicationError):
    """Исключение, возникающее при ошибках интеграции с внешними сервисами."""


class NotFoundError(ApplicationError):
    """При попытке взаимодействия с сущностью, которая не существует."""


class LinkIsNotSupportedError(ApplicationError):
    """При попытке работы с неподдерживаемой ссылкой."""


class LinkIsIncorrectError(ApplicationError):
    """При ошибке получения уведомлений по ссылке."""
