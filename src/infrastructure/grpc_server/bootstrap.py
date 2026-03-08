from dishka import AsyncContainer
from dishka.integrations.grpcio import DishkaAioInterceptor
from grpc.aio import Server, server

import infrastructure.grpc.protos.scrapper_service.scrapper_service_pb2_grpc as pb2_grpc
from infrastructure.grpc_server.middlewares.log import LoggingAioInterceptor
from infrastructure.grpc_server.servicer import ScrapperServiceServicer


def create_server(grpc_endpoint: str, container: AsyncContainer) -> Server:
    """Создает и настраивает grpc сервер."""
    app = server(
        interceptors=[LoggingAioInterceptor(), DishkaAioInterceptor(container)]
    )

    pb2_grpc.add_ScrapperServiceServicer_to_server(
        servicer=ScrapperServiceServicer(), server=app
    )
    app.add_insecure_port(grpc_endpoint)

    return app
