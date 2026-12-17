
FROM python:3.12-slim-trixie AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && \
    apt-get upgrade -y && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /build

COPY app/requirements.txt .

RUN python -m pip wheel \
    --no-cache-dir \
    --wheel-dir /wheels \
    -r requirements.txt


FROM python:3.12-slim-trixie AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus-multiproc

RUN apt-get update && \
    apt-get upgrade -y && \
    rm -rf /var/lib/apt/lists/*

RUN groupadd --system app && \
    useradd --system --gid app --create-home app

WORKDIR /app

COPY app/requirements.txt .

COPY --from=builder /wheels /wheels

RUN python -m pip install \
    --no-cache-dir \
    --no-index \
    --find-links=/wheels \
    -r requirements.txt && \
    rm -rf /wheels

COPY --chown=app:app app/src ./src
COPY --chown=app:app app/migrations ./migrations
COPY --chown=app:app gunicorn.conf.py ./gunicorn.conf.py

USER app

EXPOSE 8000 9100

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"]

CMD ["gunicorn", \
     "--config", "/app/gunicorn.conf.py", \
     "--bind=0.0.0.0:8000", \
     "--workers=2", \
     "--threads=4", \
     "--timeout=30", \
     "--access-logfile=-", \
     "--error-logfile=-", \
     "src:create_app()"]
