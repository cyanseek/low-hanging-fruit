# Contributing

Thank you for improving Low-Hanging Fruit. Contributions are welcome for source
adapters, deterministic verifiers, reporting, cross-platform behavior,
documentation, and carefully bounded research workflows.

## Set up

Python 3.11+ and [uv](https://docs.astral.sh/uv/) are recommended:

```bash
uv sync --all-extras --dev
uv run lhf demo --output-dir .tmp/demo
uv run lhf validate .tmp/demo
```

Without uv, create a standard virtual environment and run
`python -m pip install -e ".[dev]"`.

## Before opening a pull request

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src
uv run pytest -q
uv run python scripts/sync_skill.py --check
uv run python scripts/check_bilingual_parity.py
uv build
```

Behavior changes need focused tests and matching public documentation. If a
stable Pydantic model changes, regenerate schemas with
`uv run python scripts/export_schemas.py` and review the diff.

## Design constraints

- `.agents/skills/low-hanging-fruit/` is the canonical Skill source; never edit
  the package copy directly.
- Keep English and Chinese functionality, commands, claims, and safety
  boundaries aligned.
- Preserve correctness, statement match, and novelty as separate gates.
- Never execute untrusted external or model-generated code.
- Source adapter tests use static fixtures, not live APIs.
- New verifiers must use a narrow data contract, include a negative control, and
  never evaluate arbitrary submitted code.

Keep pull requests focused. Describe what changed, why it matters, which checks
ran, and any evidence or compatibility limits. By contributing, you agree that
your contribution is licensed under Apache-2.0.
