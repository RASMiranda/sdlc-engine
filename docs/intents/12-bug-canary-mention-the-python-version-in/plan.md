# Plan: state the required Python version in README's Develop section (#12)

Source: `spec.md` in this directory. Size: one reviewable PR (one sentence, one file).

## Files that change (and why)

- `README.md`, `## Develop` only (currently lines 61-66). Insert one prose sentence and a blank line between the
  `## Develop` heading and the opening ```` ```bash ```` fence. Suggested wording:
  "These commands need Python 3.12 or later (`requires-python` in `pyproject.toml` is the source of truth) and are for a
  person running them locally." Addresses a person, names the source (Req 1-3, 6).
- Nothing else. Not touched: the code block lines 63-66, the top "Python 3.12 or later" bullet (line 8), `pyproject.toml`,
  `CHANGELOG.md`, workflows, tests (Req 4, 5, 8).

## Order of work

1. Confirm `requires-python = ">=3.12"` in `pyproject.toml` (line 11).
2. Add the sentence to `README.md`.
3. Review `git diff main`: only added lines inside Develop, no code-block line in the diff.

## Risks

- Version drift: the number now lives in two README places plus `pyproject.toml`. Mitigated by naming `pyproject.toml` as
  the source; the spec rejects a parsing test as more upkeep than value.
- Wording that suggests an agent stage runs the commands, against ADR-037 and CLAUDE.md. Keep it person-directed.
- Privacy guard: no project name or personal data in the sentence; `tests/test_guard_engine.py` covers it.
- No ADR conflict found (D-008 goes through the normal path).

## Proof

- No new test, by the spec's non-goals (a failing-test-first step does not apply to a prose change).
- Existing suite unchanged, run by a person or the CI `pytest` check, never an agent stage: `python -m pytest -q`.
- `git diff main --stat` shows only `README.md`; `git diff main` shows only added prose lines in Develop.
- Manual: the version in the sentence equals `requires-python` in `pyproject.toml`.

## Tasks

- [ ] Add the one sentence before the code block in `README.md` `## Develop`, stating "Python 3.12 or later" and naming
      `pyproject.toml`.
- [ ] Check the code block and the top bullet are byte-for-byte unchanged.
- [ ] Check `git diff main` touches only `README.md`.
- [ ] Check the text has no project name, personal data or secret, and does not imply an agent runs the commands.
- [ ] Leave the CI `pytest` check to confirm the suite passes.

## Open decisions for a human

- Repeat "3.12 or later" (assumed) or only point to the top bullet.
- No `CHANGELOG.md` entry (assumed; protected, so a person would write one).
