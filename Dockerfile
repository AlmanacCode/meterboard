FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

RUN pip install --no-cache-dir uv
WORKDIR /app
COPY apps/api/pyproject.toml ./pyproject.toml
COPY apps/api/src ./src
RUN uv sync --no-dev

RUN useradd --create-home --uid 10001 meterboard
USER meterboard
EXPOSE 8000
CMD ["uvicorn", "meterboard.api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
