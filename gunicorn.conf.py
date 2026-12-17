
import os

from prometheus_client import multiprocess


def child_exit(server, worker):
    multiprocess.mark_process_dead(worker.pid)


def on_starting(server):
    metrics_dir = os.environ.get("PROMETHEUS_MULTIPROC_DIR")
    if not metrics_dir:
        raise RuntimeError("PROMETHEUS_MULTIPROC_DIR must be configured")

    os.makedirs(metrics_dir, exist_ok=True)

    for filename in os.listdir(metrics_dir):
        file_path = os.path.join(metrics_dir, filename)
        if os.path.isfile(file_path):
            os.remove(file_path)
