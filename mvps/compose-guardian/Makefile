.PHONY: install test lint typecheck validate lock

install:
	python -m pip install -e '.[dev]'

test:
	pytest

lint:
	ruff check src tests

typecheck:
	mypy src

validate: lint test
	python -m compileall -q src

lock:
	uv lock
	uv sync --all-extras --dev
