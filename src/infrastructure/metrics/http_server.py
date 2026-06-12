from threading import Thread
from wsgiref.simple_server import WSGIServer

from prometheus_client import CollectorRegistry, multiprocess, start_http_server


def start_metrics_server(host: str, port: int) -> tuple[WSGIServer, Thread]:
    """Запускает HTTP endpoint с prometheus-метриками на отдельном порту."""
    registry = CollectorRegistry(support_collectors_without_names=True)
    multiprocess.MultiProcessCollector(registry)

    return start_http_server(port=port, addr=host, registry=registry)
