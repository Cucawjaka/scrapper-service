from errors.program_error import ProgramError


class InfrastructureError(ProgramError):
    """Базовое исключение для ошибок, возникающих в инфраструктурном слое."""


class TransactionAlreadyStartedError(InfrastructureError):
    """Ошибка при попытке повторного открытия транзакции."""


class RetryableHTTPError(InfrastructureError):
    """Исключение, которое должно быть обработано повторно."""


class ChatIdMissingError(InfrastructureError):
    """Ошибка при отстуствии chat_id в запросе."""
