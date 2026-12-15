.PHONY: up test lint verify

up:
	docker compose up --build

test:
	uv run --frozen pytest

lint:
	uv run --frozen ruff check src tests
	uv run --frozen ruff format --check src tests
	uv run --frozen mypy --strict src tests

verify:
	uv run --frozen python -c "print('make verify: pending task T8'); raise SystemExit(1)"
