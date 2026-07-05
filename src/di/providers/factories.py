from dishka import Provider, Scope, provide

from application.factories.link import LinkFactory
from application.factories.poll_state_factory import LinkPollStateFactory
from config import PollingConfig


class FactoriesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с фабриками."""

    @provide(scope=Scope.APP)
    def link_factory(self) -> LinkFactory:
        """Функция для создания фабрики ссылок."""
        return LinkFactory()

    @provide(scope=Scope.APP)
    def poll_state_factory(self, config: PollingConfig) -> LinkPollStateFactory:
        """Функция для создания фабрики состояний опроса."""
        return LinkPollStateFactory(config=config)
