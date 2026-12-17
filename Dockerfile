# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md requirements.txt ./
COPY src ./src
COPY src/configs ./configs
COPY scripts ./scripts
COPY alembic.ini ./alembic.ini
COPY src/alembic ./src/alembic
COPY evaluation ./evaluation

RUN pip install --upgrade pip && pip install -r requirements.txt && pip install -e .

# Default: API server
EXPOSE 8000
CMD ["uvicorn", "aml_engine.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
