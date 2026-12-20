PYTHON := .venv/bin/python

.PHONY: install dev test lint format migrate api-docs seed

install:
	uv venv --python 3.12 .venv
	uv pip install --python $(PYTHON) -e "backend[dev]"

dev:
	docker compose up --build

test:
	cd backend && ../$(PYTHON) -m pytest

lint:
	cd backend && ../$(PYTHON) -m ruff check . && ../$(PYTHON) -m ruff format --check . && ../$(PYTHON) -m mypy app

format:
	cd backend && ../$(PYTHON) -m ruff format .

migrate:
	cd backend && ../$(PYTHON) -m alembic upgrade head

api-docs:
	cd backend && ../$(PYTHON) -m scripts.export_openapi

seed:
	cd backend && ../$(PYTHON) -m app.cli seed
