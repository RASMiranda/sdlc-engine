# Intent: state the required Python version in the README's Develop section (#12)

Throwaway canary for D-008, opened by the owner.

## Problem

The Develop section of `README.md` shows `pip install pytest PyYAML` and `python -m pytest -q` without saying which
Python to use. The requirement (3.12 or later) appears only in a bullet near the top of the README. A contributor who goes
straight to Develop can run the tests on an older interpreter and get confusing failures.

## Proposed outcome

- The Develop section states the required Python version next to the test commands.
- It matches `pyproject.toml` (`requires-python = ">=3.12"`), which stays the single source of truth.
- The README does not become a second place that can drift from `pyproject.toml`.
- Only README wording changes.

## Affected users and systems

- New contributors and the owner, reading the README.
- `README.md`, Develop section only.
- No engine behaviour, workflow or config changes.

## Constraints (ADRs and rules touched)

- Out of scope: `pyproject.toml`, workflows, tests, `CHANGELOG.md`, the commands themselves, a version matrix or CI changes.
- D-008: this repository consumes its own last release. The canary exercises that path and needs no exception.
- ADR-037 and CLAUDE.md: stages never execute repository code. The text is for a person running the commands locally. It
  must not suggest that an agent stage runs them.
- CLAUDE.md: no project name, personal data or secret in the text. `tests/test_guard_engine.py` enforces it.
- No protected path is touched. `README.md` is not protected.
- No conflict with `docs/DECISIONS.md` found.

## Open questions

1. Should the Develop section repeat "3.12 or later" or point to the bullet near the top? Repeating the number creates a
   second place to keep in sync.
2. Is a `CHANGELOG.md` entry wanted? The assumption is no: the change is docs-only, and the changelog is protected.
