FROM python:3.12.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.7.13 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1

RUN useradd --create-home app && mkdir -p /run/secrets /data/database /data/documents \
    && chown -R app:app /data
COPY src/ src/
COPY alembic.ini ./
COPY migrations/ migrations/
USER app
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn src.main:app --host 0.0.0.0 --port 8000"]
