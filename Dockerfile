# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md requirements-llm.txt ./
COPY src ./src
COPY configs ./configs
COPY scripts ./scripts
COPY alembic.ini ./alembic.ini
COPY alembic ./alembic

RUN pip install --upgrade pip && pip install -e ".[mcp]" && pip install -r requirements-llm.txt

# Default: API server
EXPOSE 8000
CMD ["uvicorn", "aml_engine.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
