# Intent: name the required Python version next to the test commands (#20)

## Problem

The README "Develop" section shows `pip install pytest PyYAML` and `python -m pytest -q` without saying which Python
version they need. The version is stated only higher up, in the bullet list (line 8: "Python 3.12 or later"), and in
`pyproject.toml` (`requires-python = ">=3.12"`), which the README calls the single source of truth. A contributor who goes
straight to "Develop" can try an older interpreter. The issue is also a throwaway canary: its purpose is to show that a
stage runs at the v0.2.3 pin (D-008).

## Proposed outcome

A reader of the "Develop" section sees the required Python version next to the test commands. It agrees with
`pyproject.toml`, which stays the source of truth, so the README gains no conflicting number.

In scope: one statement of the version in the "Develop" section, and nothing else.

Out of scope:
- `pyproject.toml`, README line 8, the "Status" section, `CHANGELOG.md` and the version number.
- Any test or tooling that keeps the README and `pyproject.toml` in step.
- A release, a version bump or a `v*` tag.
- Workflows, the pin, `src/`, and any new decision record.
- Rewording the existing commands.

Per the issue, nothing is merged. The owner closes the issue and its draft pull request after a stage has run.

## Affected users and systems

- Contributors and the maintainer who run the tests locally.
- `README.md`, the "Develop" section only.
- The stage run at the v0.2.3 pin, which this canary exercises.

## Constraints

- D-008: this repository consumes its own last release, pinned by full SHA. This issue checks that run and changes no pin.
- D-005: a release happens only by merging a release PR. No tag is created, moved or pushed.
- CLAUDE.md: no project name, personal data or secret in the text (`tests/test_guard_engine.py` enforces it). Stages never
  execute repository code, so no `python`, `pytest` or `pip` runs in the stage. The pull request's own checks are the evidence.
- No decision in D-001 to D-009 covers README wording, and none conflicts with this intent. The "ADR-037" that one
  subagent cited is not a decision in this repository, so it is not cited here.
- I did not read the build stage's `writes` list. The build stage should confirm that `README.md` is writable.

## Open questions

1. Should the README change at all, or is the stage run the only goal of this canary?
2. Wording: ">=3.12", "3.12 or later" (the line 8 wording), or both? Default: reuse line 8's wording.
3. Should line 8 stay as it is, or point to the "Develop" statement? Default: it stays.
4. Is a drift test between the README and `pyproject.toml` wanted? Default: separate issue, out of scope.
5. Does a README-only change skip a `CHANGELOG.md` entry?
6. Is the issue comment enough to record the canary result, or does a decision entry belong in `docs/DECISIONS.md`?
