import os

from prometheus_client import CollectorRegistry, multiprocess, start_http_server


METRICS_HTTPD = None
METRICS_THREAD = None


def on_starting(server):
    metrics_dir = os.environ.get("PROMETHEUS_MULTIPROC_DIR")

    if not metrics_dir:
        raise RuntimeError("PROMETHEUS_MULTIPROC_DIR must be configured")

    os.makedirs(metrics_dir, exist_ok=True)

    for filename in os.listdir(metrics_dir):
        file_path = os.path.join(metrics_dir, filename)

        if os.path.isfile(file_path):
            os.remove(file_path)


def when_ready(server):
    global METRICS_HTTPD, METRICS_THREAD

    registry = CollectorRegistry()
    multiprocess.MultiProcessCollector(registry)

    METRICS_HTTPD, METRICS_THREAD = start_http_server(
        port=9100,
        addr="0.0.0.0",
        registry=registry,
    )

    server.log.info("Prometheus metrics server listening on port 9100")


def child_exit(server, worker):
    multiprocess.mark_process_dead(worker.pid)