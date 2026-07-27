FROM python:3.13.5-slim-bookworm@sha256:4c2cf9917bd1cbacc5e9b07320025bdb7cdf2df7b0ceaccb55e9dd7e30987419 AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

RUN pip install --no-cache-dir uv==0.11.6
WORKDIR /app
COPY apps/api/pyproject.toml ./pyproject.toml
COPY apps/api/uv.lock ./uv.lock
COPY apps/api/src ./src
RUN uv sync --frozen --no-dev

RUN useradd --create-home --uid 10001 meterboard
USER meterboard
EXPOSE 8000
CMD ["uvicorn", "meterboard.api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
