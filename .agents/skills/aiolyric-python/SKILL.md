---
name: aiolyric-python
description: Work on aiolyric, the Python library for the Honeywell Lyric (Resideo) API. Use when changing its models, client, update methods, tests or packaging, or when running its lint, type check, test or build tasks.
---

# aiolyric Python

The `aiolyric` package is the library Home Assistant's `lyric` integration uses to read and control Honeywell Lyric thermostats through Resideo's API.

## Tasks

All tasks live in `mise.toml` and run from the repository root. mise provides Python and uv, and `uv run --frozen` keeps `.venv` in step with `uv.lock`.

- **Lint, type check, test and build**: `mise run check`, which is what CI runs
- **Lint**: `mise run lint` (Ruff and its format check)
- **Type check**: `mise run typecheck`
- **Format**: `mise run format`
- **Test all**: `mise run test`, which fails under 95% coverage
- **Test single**: `uv run --frozen pytest tests/test_module.py::test_function`, which skips coverage
- **Build**: `mise run build`, which also checks the package's metadata with `twine check`. That doesn't prove PyPI will accept it

`hk check --all` runs the Markdown, YAML and GitHub Actions lints, plus Ruff. After changing a dependency in `pyproject.toml`, run `uv lock` and commit `uv.lock` with it.

## Code Style

- **Python**: the `requires-python` version in `pyproject.toml`, which follows Home Assistant. Don't use `from __future__ import annotations`.
- **Formatting**: 4-space indentation, Ruff formatter, 88 char line length
- **Imports**: sorted by Ruff, absolute imports for parent modules
- **Types**: Use type hints, prefer `|` union syntax. The models are plain classes with a property per field, reading the JSON they were given (`LyricBaseObject` in `aiolyric/objects/base.py`)
- **Naming**: snake_case for variables/functions, PascalCase for classes
- **Error handling**: Use specific exceptions, avoid bare except clauses
- **Docstrings**: Google-style, present tense

## API responses

- Check field names and casing against Resideo's docs at <https://developer.honeywellhome.com/lyric/apis>. Live responses sometimes differ from the docs (for example `Enabled` and `Day`), so read the documented key first and fall back to the observed one rather than replacing it.
- Ask contributors for a redacted live response when a field isn't in the public docs.

## Tests

- pytest with plain asserts, no snapshots. `asyncio_mode` is `auto`.
- The `mock_api` fixture answers Resideo's URLs from a local server (aiointercept). Each test adds the answers it needs, with the address from `API_URL` in `tests/__init__.py`, not the library's `BASE_URL`. The test fails if a request had no answer or an answer was never used.
- `tests/fixtures/` holds Honeywell's documented responses. Its `README.md` says where each came from and which values to replace when adding one.
- Write expected values out rather than reading them back from the fixture.
- For update methods, assert on the JSON actually sent (see `last_sent_json` in `tests/test_init.py`), not only that the call succeeds.
