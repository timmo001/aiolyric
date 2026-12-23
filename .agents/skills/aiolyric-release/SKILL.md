---
name: aiolyric-release
description: Release aiolyric to PyPI. Use when preparing or publishing a GitHub release, choosing the next version, writing release notes, checking what a release published, or debugging .github/workflows/release.yml.
---

# Releasing aiolyric

Publishing a non-prerelease GitHub release runs `.github/workflows/release.yml`, which builds the package and publishes it to PyPI as `aiolyric`.

Releasing is a public, irreversible publish. Create a tag or release only when the user asks, and use their chosen version.

## Versions

- Tags are the exact version with no `v` prefix, as in `2.1.2`.
- Nothing needs bumping before a release. `version` in `pyproject.toml` stays `0.0.0`, and the workflow sets it from the tag with `uv version`.
- Patch for fixes, dependency updates and maintenance, minor for new fields or methods, major for breaking API changes such as renamed properties or removed methods.

## Release

Check `master` has passed the Check workflow first, so the release builds the same commit that passed.

### Notes

Write the notes from `git log <previous version>..<master commit>`, with the `groundwork-release-notes` skill. That's a shared skill, not one in this repository. For aiolyric:

- The reader is someone calling the library, usually Home Assistant's `lyric` integration. Name the methods, properties and exceptions that changed in backticks.
- Anything that breaks a caller, such as a renamed property, a removed method or an exception that's raised or caught differently, goes under `### Breaking` with how to update.
- Say so in the opening sentence when nothing in the package's code changed.

### Publish

```bash
gh release create <version> --target <master commit sha> --title <version> --notes-file notes.md
```

`--target` needs the full 40-character SHA (`git rev-parse <sha>`). GitHub rejects a short one.

To fix notes after publishing, `gh release edit <version> --notes-file notes.md`.

## Checks

```bash
gh run list -R timmo001/aiolyric --workflow release.yml --limit 1
curl -s https://pypi.org/pypi/aiolyric/json | jq -r .info.version
```

## Setup

PyPI trusted publishing on `aiolyric` must allow `timmo001/aiolyric`, workflow `release.yml`, no environment. It only needs redoing if the workflow is renamed.

## After a release

Home Assistant pins aiolyric in its `lyric` integration. Bumping it there is a separate Home Assistant core pull request, done only when the user asks.
