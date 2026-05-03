from dishka import Provider, Scope, provide

from application.factories.link import LinkFactory
from application.use_cases.list_links import ListLinksUseCase
from application.use_cases.track_link import TrackLinkUseCase
from application.use_cases.untrack_link import UntrackLinkUseCase
from infrastructure.rest_server.handlers.interfaces import (
    IListLinksHandler,
    ITrackLinkHandler,
    IUntrackLinkHandler,
)
from infrastructure.rest_server.handlers.plain.list_links import PlainListLinksHandler
from infrastructure.rest_server.handlers.plain.track_link import PlainTrackLinkHandler
from infrastructure.rest_server.handlers.plain.untrack_link import (
    PlainUntrackLinkHandler,
)


class PlainHandlersProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с хэндлерами запросов."""

    @provide(scope=Scope.REQUEST)
    def cache_invalidating_track_link_handler(
        self,
        link_factory: LinkFactory,
        use_case: TrackLinkUseCase,
    ) -> ITrackLinkHandler:
        """Создает экземпляр PlainTrackLinkHandler."""
        return PlainTrackLinkHandler(link_factory=link_factory, use_case=use_case)

    @provide(scope=Scope.REQUEST)
    def chached_list_links_handler(
        self,
        use_case: ListLinksUseCase,
    ) -> IListLinksHandler:
        """Создает экземпляр PlainListLinksHandler."""
        return PlainListLinksHandler(use_case=use_case)

    @provide(scope=Scope.REQUEST)
    def cache_invalidating_untrack_link_handler(
        self,
        use_case: UntrackLinkUseCase,
    ) -> IUntrackLinkHandler:
        """Создает экземпляр PlainUntrackLinkHandler."""
        return PlainUntrackLinkHandler(use_case=use_case)
