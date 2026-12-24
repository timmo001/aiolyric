# aiolyric - Agent Guidelines

Python library for the Honeywell Lyric API. Home Assistant's `lyric` integration
uses it.

## Checks

- `mise run check` lints, type checks, tests and builds, the same as CI. Run it
  before handing a change over. `mise run format` writes fixes.
- `hk check --all` runs the Markdown, YAML and GitHub Actions lints, plus Ruff.
  `hk.pkl` is also the pre-push hook: install it once with `hk install`.
- Python, uv and the linters are pinned in `mise.toml`, and Python packages in
  `pyproject.toml`. After changing one, run `mise lock` or `uv lock` and commit
  the lock file with it.

## How changes land

- Changes go straight to `master` once the user has reviewed them, with a short
  imperative commit subject. Don't commit or push before that review.
- Upkeep makes the dependency updates, not Renovate, and only pushes one after
  `mise run check` passes. One that only changes workflows is left to CI.
  `renovate.json` turns Renovate off, and Upkeep reads its other settings.
- Pushing doesn't release anything. A published GitHub release does.
- `tooling.yml` records the Home Assistant Core release aiolyric was last
  reviewed against. Set `reviewed` once a newer one has been reviewed.

## Skills

- `aiolyric-python`: tasks, code style, API response handling and tests
- `aiolyric-release`: versions, release notes and publishing to PyPI
