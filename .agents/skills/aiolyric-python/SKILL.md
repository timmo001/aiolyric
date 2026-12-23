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
- **Types**: Use type hints, prefer `|` union syntax. The models are plain classes with a property per field, reading the JSON they were given (`LyricBaseObject` in `aiolyric/objects/base.py`). mypy is strict, but takes a property's return type on trust, because JSON is `Any`:
  - A property that gives None when its key is missing is `| None`. One with a default has the default's type, though it still gives None if Honeywell sends `null`. No known answer does that.
  - Take the type from Honeywell's documented answer, or its docs, not from the name. Readings and setpoints are `float`, even where the example is whole. `test_values_fit_their_types` checks them against the answers in the tests, so add a new key to one.
  - Dicts keyed by an ID from the JSON have `| None` keys, as the ID can be missing.
- **Naming**: snake_case for variables/functions, PascalCase for classes
- **Error handling**: Use specific exceptions, avoid bare except clauses
- **Docstrings**: Google-style, present tense

## Errors

- Everything that goes wrong between aiolyric and Honeywell is a `LyricException`. Only a 401 is a `LyricAuthenticationException`, and `LyricConnectionError` means there was no answer, or only part of a 200 to a GET. Errors from `async_get_access_token` pass through untouched, because Home Assistant reads their type.
- Once Honeywell has given a status, that status counts, even if the rest of the answer never comes: a 401 must stay an authentication error, and a 200 to a POST or PUT is returned without reading its body.
- `args` holds one dict with `request`, `response` and `status`, which Home Assistant reads as `args[0]`. `status`, `code` and `response` on the exception read from it. `reason` is an attribute, not an argument: it says why when the status doesn't. `str()` is one short sentence, because Home Assistant shows it on the integration's card and in its log.
- Never put the access token or API key in an error. Build `args[0]` with `_error_details` in `aiolyric/client.py`, and raise outside the `except` block: aiohttp's errors hold the whole address, and would show as this one's context. Secrets under 8 characters are only hidden where they're named `apikey`, so they don't spoil other words.
- Read JSON with `_get_json` in `aiolyric/client.py`, passing a function that turns it into models. It only calls `client.get`, as Home Assistant's tests have clients with nothing else. The function raises `TypeError` for the wrong shape (see `_objects` in `aiolyric/__init__.py`), so store nothing until `_get_json` returns. Don't parse the answers to updates: they may be empty.

## Changes

- Honeywell wants the mode and both setpoints with every thermostat change, so `update_thermostat` fills in what it wasn't given. Do that inside the device's lock, so it reads what the change before it stored. An update that fills nothing in needs no lock.
- Home Assistant makes a new `LyricDevice` over the stored answer for each call, and a refresh can replace that answer in the middle of a change. After a 200, write what was sent into the JSON of the device handed in and of the one stored now, not onto the object.
- A read can begin before a change and end after it, with the values from before. A `get_` method that stores devices takes `_change_count` before it asks, and calls `_write_changes_since` before it stores the answer. Leave a read that began after the change as it is: it's newer.
- Only match devices by a `device_id` that's set. Two without one aren't the same device.

## API responses

- Check field names and casing against Resideo's docs at <https://developer.honeywellhome.com/lyric/apis>. Live responses sometimes differ from the docs (for example `Enabled` and `Day`), so read the documented key first and fall back to the observed one rather than replacing it.
- Ask contributors for a redacted live response when a field isn't in the public docs.

## Tests

- pytest with plain asserts, no snapshots. `asyncio_mode` is `auto`.
- The `mock_api` fixture answers Resideo's URLs from a local server (aiointercept). Each test adds the answers it needs, with the address from `API_URL` in `tests/__init__.py`, not the library's `BASE_URL`. The test fails if a request had no answer or an answer was never used.
- `tests/fixtures/` holds Honeywell's documented responses. Its `README.md` says where each came from and which values to replace when adding one.
- `broken_api` in `tests/test_init.py` stops in the middle of an answer, which aiointercept can't. Shorten `REQUEST_TIMEOUT` when a test waits for it, and check errors with `assert_no_secrets`.
- Write expected values out rather than reading them back from the fixture.
- For update methods, assert on the JSON actually sent (see `last_sent_json` in `tests/test_init.py`), not only that the call succeeds. `Thermostat` there keeps what several changes sent, and holds an answer back until the test says so. `Read` does the same for a read.
