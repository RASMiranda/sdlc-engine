# Spec: state the required Python version in the README's Develop section (#12)

Throwaway canary for D-008. Source: `intent.md` in this directory.

## Requirements

1. The `## Develop` section of `README.md` states the required Python version in a sentence placed immediately before the
   code block that holds `pip install pytest PyYAML` and `python -m pytest -q`.
2. The stated version is "Python 3.12 or later", equal to `requires-python = ">=3.12"` in `pyproject.toml`.
3. The sentence names `pyproject.toml` as the source of truth, so a reader knows where a change would be made.
4. The code block and the two commands are unchanged, byte for byte.
5. Only the Develop section of `README.md` changes. No other line of `README.md` and no other file is modified, including
   `pyproject.toml`, workflows, tests and `CHANGELOG.md`.
6. The new text does not say or imply that an agent stage runs the commands (ADR-037, CLAUDE.md).
7. The new text contains no project name, personal data or secret; `tests/test_guard_engine.py` passes unchanged.
8. The existing "Python 3.12 or later" bullet near the top of the README stays as it is.

## Acceptance criteria

- **Given** a contributor opens `README.md` and goes straight to `## Develop`, **when** they read the text before the
  commands, **then** it says Python 3.12 or later is required.
- **Given** `pyproject.toml` has `requires-python = ">=3.12"`, **when** the README is compared with it, **then** the
  version in Develop is the same.
- **Given** the change is applied, **when** `git diff` is run against `main`, **then** it shows only added or reworded
  prose lines inside `## Develop` of `README.md`, and the code block lines are not in the diff.
- **Given** the change is applied, **when** the test suite runs, **then** every test passes with no test edited.
- **Given** the change is applied, **when** the Develop text is read, **then** it addresses a person running commands
  locally and never an agent stage.

## Non-goals

- Changing `pyproject.toml`, the commands, workflows, tests or CI, or adding a version matrix.
- A `CHANGELOG.md` entry (protected, and the change is docs-only).
- Removing or rewording the top bullet.
- Adding a test that parses the README for the version. It would add a second thing to keep in sync for a one-line note.

## Concerns flagged

- None conflict with an ADR, a guardrail or a privacy or safety rule. D-008 needs no exception: the canary goes through
  the normal path. ADR-037 and CLAUDE.md are respected by Requirement 6.
- Decision for a human (open question 1 of the intent): this spec assumes the Develop section repeats "3.12 or later" and
  points to `pyproject.toml`. If the owner prefers only a pointer to the top bullet with no number, Requirements 1 to 3
  change. Repeating the number adds a second place to update if `requires-python` changes.
- Decision for a human (open question 2): this spec assumes no `CHANGELOG.md` entry. An agent cannot write it anyway.
- Process note: the spec was written directly from the intent. The product-owner and stakeholder subagents were not run,
  as the change is one sentence in one file.

## Test plan

- Existing suite, unchanged: `python -m pytest -q`, run by a person or by the CI `pytest` check, never by an agent stage.
  It covers the privacy guard (Requirement 7).
- Review of the diff against the acceptance criteria: only `README.md` changed, only inside Develop, and the code block is
  untouched (Requirements 4 and 5).
- Manual check: the version in the new sentence equals `requires-python` in `pyproject.toml` (Requirement 2).
- No new automated test (see Non-goals).
