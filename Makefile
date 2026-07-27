PYTHON_PROJECT := apps/api
WEB_PROJECT := apps/web

.PHONY: install test lint build verify dev-api dev-web

install:
	uv sync --project $(PYTHON_PROJECT)
	npm --prefix $(WEB_PROJECT) install

test:
	uv run --project $(PYTHON_PROJECT) pytest
	npm --prefix $(WEB_PROJECT) test

lint:
	uv run --project $(PYTHON_PROJECT) ruff check $(PYTHON_PROJECT)/src $(PYTHON_PROJECT)/tests
	npm --prefix $(WEB_PROJECT) run lint
	npm --prefix $(WEB_PROJECT) run typecheck

build:
	npm --prefix $(WEB_PROJECT) run build

verify: test lint build

dev-api:
	uv run --project $(PYTHON_PROJECT) uvicorn meterboard.api:app --reload --port 8000

dev-web:
	npm --prefix $(WEB_PROJECT) run dev
