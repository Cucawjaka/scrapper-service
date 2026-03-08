from dishka import AsyncContainer
from grpc.aio import Server
from pytest_mock import MockerFixture

from infrastructure.grpc_server.bootstrap import create_server


def test_create_server(mocker: MockerFixture) -> None:
    """Проверяет сборку grpc сервера."""
    container = mocker.Mock(spec=AsyncContainer)
    app_mock = mocker.Mock(spec=Server)

    server_mock = mocker.patch(
        "infrastructure.grpc_server.bootstrap.server",
        return_value=app_mock,
    )
    logging_interceptor_mock = mocker.patch(
        "infrastructure.grpc_server.bootstrap.LoggingAioInterceptor"
    )
    dishka_interceptor_mock = mocker.patch(
        "infrastructure.grpc_server.bootstrap.DishkaAioInterceptor"
    )
    bot_service_servicer_mock = mocker.patch(
        "infrastructure.grpc_server.bootstrap.ScrapperServiceServicer"
    )
    add_servicer_mock = mocker.patch(
        "infrastructure.grpc_server.bootstrap.pb2_grpc.add_ScrapperServiceServicer_to_server"
    )

    create_server("127.0.0.1:50051", container)

    server_mock.assert_called_once_with(
        interceptors=[
            logging_interceptor_mock.return_value,
            dishka_interceptor_mock.return_value,
        ]
    )
    dishka_interceptor_mock.assert_called_once_with(container)
    add_servicer_mock.assert_called_once_with(
        servicer=bot_service_servicer_mock.return_value,
        server=app_mock,
    )
    app_mock.add_insecure_port.assert_called_once_with("127.0.0.1:50051")
