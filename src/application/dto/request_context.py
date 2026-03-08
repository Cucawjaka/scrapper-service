from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RequestContextDTO:
    """DTO для передачи контекста запроса между слоями приложения."""

    trace_id: str
