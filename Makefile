# Developer shortcuts. Every recipe is a plain command so it works the same from
# PowerShell, cmd or Git Bash (GNU make on Windows: `winget install ezwinports.make`).

.DEFAULT_GOAL := help
.PHONY: help install dev test lint format typecheck check up down logs db-shell db-reset

help:
	@echo "install    install Python deps and the pre-commit hook"
	@echo "dev        start Postgres, then the API with hot reload on :8000"
	@echo "test       run the test suite with coverage"
	@echo "lint       ruff lint + format check"
	@echo "format     auto-fix lint issues and format the code"
	@echo "typecheck  mypy (strict) on app/"
	@echo "check      lint + typecheck + test (what CI runs)"
	@echo "up         start the docker compose stack in the background"
	@echo "down       stop the stack (data is kept)"
	@echo "logs       follow the stack's logs"
	@echo "db-shell   open psql inside the db container"
	@echo "db-reset   stop the stack and DELETE the database volume"

install:
	uv sync
	uv run pre-commit install

dev: up
	uv run uvicorn app.main:app --reload

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy

check: lint typecheck test

up:
	docker compose up -d --wait

down:
	docker compose down

logs:
	docker compose logs -f

db-shell:
	docker compose exec db psql -U postinglens -d postinglens

db-reset:
	docker compose down -v
