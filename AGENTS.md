# Repository Guidelines

## Project Structure & Module Organization
- `cli/` Python package root; publishable via `pyproject.toml`.
- `cli/cflr/` CLI source (Typer app): `cli.py`, `sso.py`, `__main__.py`.
- `docs/` static docs and examples.
- Tests (add): `cli/tests/` with `test_*.py` files.

## Build, Test, and Development Commands
- Create/activate env: `uv venv && source .venv/bin/activate`.
- Install deps + dev tools: `uv sync --group dev`.
- Run CLI: `uv run cflr --help` or `uv run python -m cflr`.
- Lint: `uv run ruff check cli`.
- Format: `uv run black cli`.
- Tests: `uv run pytest -q` (once tests exist).

### Dependency Groups vs Extras
- We use uv `[dependency-groups]` for dev tooling (ruff/black/pytest). Install with: `uv sync --group dev`.
- We do not publish a `.[dev]` extra; consumers install the base package only. Use groups during development and CI.

## Coding Style & Naming Conventions
- Language: Python 3.11+; 4‑space indentation; type hints preferred.
- Modules and files: `snake_case.py`; packages use `lowercase`.
- Functions/variables: `snake_case`; classes: `CapWords`.
- Keep functions small; prefer pure helpers for API logic.
- Tools: Ruff (E501 ignored), Black (default line length), Pytest.

## Testing Guidelines
- Framework: Pytest. Place tests under `cli/tests/`.
- Naming: files `test_*.py`; tests `test_*` functions; use fixtures for HTTP.
- Coverage: target meaningful unit tests around `sso` flows (list/enable/disable) by mocking `httpx` and environment variables.
- Run: `pytest -q`; with coverage (optional): `pytest -q --cov=cflr`.

## Commit & Pull Request Guidelines
- Atomic commits only: one logical change per commit; include code + related tests/docs; keep reversible. Do not mix refactors with features.
- Conventional Commits (e.g., `feat(cli): add sso enable`), scope like `cli`, `docs`.
- Keep commits focused; include rationale in body when changing behavior.
- MUST run checks before committing: `just check` (ruff + black) and tests `just test`.
- PRs: one feature/fix per PR; include summary, linked issue, repro/verify steps, and sample output/screenshots. Ensure checks pass locally: lint, format, tests.

## Security & Configuration Tips
- Required env vars: `CLOUDFLARE_EMAIL`, `CLOUDFLARE_API_KEY`.
- Never hardcode secrets or commit `.env`. Prefer a secrets manager; for local work export in shell or use `direnv`.
- Network calls use `httpx`; handle errors with clear messages and avoid leaking secrets in logs.

## Architecture Overview
- Thin Typer command layer (`cli.py`) delegates to feature modules (e.g., `sso.py`).
- HTTP concerns isolated per feature; prefer small helpers and explicit data shapes (pydantic as needed).
