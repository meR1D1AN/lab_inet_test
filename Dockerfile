FROM ghcr.io/astral-sh/uv:0.11.31-python3.14-trixie-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY src ./src

WORKDIR /app/src

RUN mkdir -p /app/logs /app/src/staticfiles

EXPOSE 8000

CMD ["sh", "-c", "uv run python manage.py migrate && uv run python manage.py csu && uv run python manage.py collectstatic --noinput && uv run gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2"]
