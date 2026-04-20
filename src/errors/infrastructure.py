from errors.program_error import ProgramError


class InfrastructureError(ProgramError):
    """Базовое исключение для ошибок, возникающих в инфраструктурном слое."""


class TransactionAlreadyStartedError(InfrastructureError):
    """Ошибка при попытке повторного открытия транзакции."""
