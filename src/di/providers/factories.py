from dishka import Provider, Scope, provide

from application.factories.link import LinkFactory


class FactoriesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с фабриками."""

    @provide(scope=Scope.APP)
    def link_factory(self) -> LinkFactory:
        """Функция для создания фабрики ссылок."""
        return LinkFactory()
