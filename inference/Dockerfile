# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.11.18-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:${PATH}"
WORKDIR /srv/inference

COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY inference_service ./inference_service

RUN useradd --create-home --uid 10001 oscc
USER oscc

EXPOSE 8001
CMD ["uvicorn", "inference_service.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8001", "--no-access-log"]
