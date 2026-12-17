
import os
import time

from flask import Response, g, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    multiprocess,
)

HTTP_REQUESTS = Counter(
    "smart_inventory_http_requests_total",
    "Total HTTP requests processed by the API.",
    ["method", "endpoint", "status"],
)

HTTP_REQUEST_DURATION = Histogram(
    "smart_inventory_http_request_duration_seconds",
    "HTTP request duration in seconds.",
    ["method", "endpoint"],
)

HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "smart_inventory_http_requests_in_progress",
    "Number of HTTP requests currently being processed.",
    multiprocess_mode="livesum",
)


def register_metrics(app):
    @app.before_request
    def before_request():
        if request.path == "/metrics":
            return

        g.metrics_start_time = time.perf_counter()
        HTTP_REQUESTS_IN_PROGRESS.inc()

    @app.after_request
    def after_request(response):
        if request.path == "/metrics":
            return response

        endpoint = request.endpoint or "unmatched"
        method = request.method

        HTTP_REQUESTS.labels(
            method=method,
            endpoint=endpoint,
            status=str(response.status_code),
        ).inc()

        start_time = getattr(g, "metrics_start_time", None)
        if start_time is not None:
            HTTP_REQUEST_DURATION.labels(
                method=method,
                endpoint=endpoint,
            ).observe(time.perf_counter() - start_time)

            HTTP_REQUESTS_IN_PROGRESS.dec()

        return response

    @app.get("/metrics")
    def metrics():
        if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
            registry = CollectorRegistry()
            multiprocess.MultiProcessCollector(registry)
        else:
            registry = REGISTRY

        return Response(
            generate_latest(registry),
            mimetype=CONTENT_TYPE_LATEST,
        )
