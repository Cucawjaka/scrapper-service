from dishka import Provider, Scope, provide

from application.factories.link import LinkFactory
from application.use_cases.list_links import ListLinksUseCase
from application.use_cases.track_link import TrackLinkUseCase
from application.use_cases.untrack_link import UntrackLinkUseCase
from infrastructure.repositories.cache.link import ListLinksResponseValkeyRepository
from infrastructure.rest_server.handlers.cache.list_links import CachedListLinksHandler
from infrastructure.rest_server.handlers.cache.track_link import (
    CacheInvalidatingTrackLinkHandler,
)
from infrastructure.rest_server.handlers.cache.untrack_link import (
    CacheInvalidatingUntrackLinkHandler,
)
from infrastructure.rest_server.handlers.interfaces import (
    IListLinksHandler,
    ITrackLinkHandler,
    IUntrackLinkHandler,
)


class CacheHandlersProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с хэндлерами запросов."""

    @provide(scope=Scope.REQUEST)
    def cache_invalidating_track_link_handler(
        self,
        link_factory: LinkFactory,
        link_cache_repository: ListLinksResponseValkeyRepository,
        use_case: TrackLinkUseCase,
    ) -> ITrackLinkHandler:
        """Создает экземпляр CacheInvalidatingTrackLinkHandler."""
        return CacheInvalidatingTrackLinkHandler(
            link_factory=link_factory,
            link_cache_repository=link_cache_repository,
            use_case=use_case,
        )

    @provide(scope=Scope.REQUEST)
    def chached_list_links_handler(
        self,
        link_cache_repository: ListLinksResponseValkeyRepository,
        use_case: ListLinksUseCase,
    ) -> IListLinksHandler:
        """Создает экземпляр CachedListLinksHandler."""
        return CachedListLinksHandler(
            link_cache_repository=link_cache_repository,
            use_case=use_case,
        )

    @provide(scope=Scope.REQUEST)
    def cache_invalidating_untrack_link_handler(
        self,
        link_cache_repository: ListLinksResponseValkeyRepository,
        use_case: UntrackLinkUseCase,
    ) -> IUntrackLinkHandler:
        """Создает экземпляр CacheInvalidatingUntrackLinkHandler."""
        return CacheInvalidatingUntrackLinkHandler(
            link_cache_repository=link_cache_repository,
            use_case=use_case,
        )
