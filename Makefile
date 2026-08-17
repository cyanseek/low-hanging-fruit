.PHONY: setup lint format test demo golden build clean

setup:
	uv sync --all-extras --dev

lint:
	uv run ruff format --check .
	uv run ruff check .
	uv run mypy src
	uv run python scripts/sync_skill.py --check
	uv run python scripts/check_bilingual_parity.py

format:
	uv run ruff format .
	uv run ruff check --fix .

test:
	uv run pytest -q

demo:
	uv run lhf demo --output-dir .tmp/demo
	uv run lhf validate .tmp/demo
	uv run lhf eval .tmp/demo

golden:
	uv run lhf eval

build:
	uv build

clean:
	uv run python scripts/clean.py
