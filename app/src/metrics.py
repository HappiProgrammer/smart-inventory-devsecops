import time

from flask import g, request
from prometheus_client import Counter, Gauge, Histogram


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
        g.metrics_start_time = time.perf_counter()
        HTTP_REQUESTS_IN_PROGRESS.inc()

    @app.after_request
    def after_request(response):
        endpoint = request.endpoint or "unmatched"

        HTTP_REQUESTS.labels(
            method=request.method,
            endpoint=endpoint,
            status=str(response.status_code),
        ).inc()

        start_time = getattr(g, "metrics_start_time", None)

        if start_time is not None:
            HTTP_REQUEST_DURATION.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(time.perf_counter() - start_time)

            HTTP_REQUESTS_IN_PROGRESS.dec()

        return response