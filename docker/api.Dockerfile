FROM python:3.13-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY alembic.ini ./alembic.ini
COPY alembic ./alembic

RUN uv sync --frozen

ENV PATH="/app/.venv/bin:${PATH}"

CMD ["uvicorn", "materialdb.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
