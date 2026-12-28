# Intent: the template ships a PreToolUse guard hook (D-009)

Issue #16, requested by the repository owner.

## Problem

A project built from the template gets permission rules in `.claude/settings.json` and nothing that checks each tool call
as it happens. Today a rule is a pattern match on the call, and the only check on what an agent wrote runs after the stage
(`check`). Inside a run, nothing stops an agent from writing to its own guard files, to `.claude/` or to `.git/`. The stages
also allow `git diff` and `git log`, which accept `--output=<file>` and so can write a file. That has not been tested
against the current permission rules.

## Proposed outcome

Stakeholder view, from the owner's side. Done means:

- The template carries a generic guard script, `scripts/hooks/guard.py`, and a PreToolUse entry in its
  `.claude/settings.json` that runs it with `python3 -I`.
- The guard is standard library only and fails closed. An unreadable input, a missing or broken script, or a missing
  `python3` ends in a refused call. Only exit code 2 blocks a call, so each of those cases must end in exit 2.
- In GitHub Actions the guard refuses writes to itself, `.claude/` and `.git/`, and refuses `git diff` and `git log` with
  `--output=`.
- Tests run the script as a process: allowed calls, refused calls, unreadable input, and a missing or broken script.
- D-009 is recorded in `docs/DECISIONS.md`. `docs/SECURITY-MODEL.md` describes the one exception to "stages never execute
  repository code". 0.2.3 is in `CHANGELOG.md` and `pyproject.toml`, released by merging a release PR (D-005), not breaking.

Product owner view, scope:

- In: the points above, and the wording that the hook is a pattern match, not a sandbox.
- Out: running the hook from the pinned engine checkout (a named follow-up); a `check-project` rule that requires the hook
  (existing projects copy it by hand); any change to a project already in use; any breaking change; any claim that the hook
  is a sandbox.

## Affected users and systems

- Owners of projects made from the template, and the agents that run in them.
- Existing consumers: unaffected until they copy the hook. A later fix to the hook reaches a project only by that project
  copying it again, not through a pin bump.
- The template, the engine's own tests, `docs/DECISIONS.md`, `docs/SECURITY-MODEL.md`, `CHANGELOG.md`, `pyproject.toml`.
- Who writes what: `template/**`, `CHANGELOG.md`, `pyproject.toml`, `docs/DECISIONS.md` and `docs/SECURITY-MODEL.md` are
  protected paths, so a person applies them. The build stage may write only tests (and only where the config allows). The
  spec and plan must mark which parts are the person's.

## Constraints (ADRs and rules it touches)

- **CLAUDE.md and D-001 / ADR-037: stages never execute repository code.** The hook is repository code, run in the process
  that holds the tokens. D-009 must name itself as the single exception and give the reason. The reason offered: no agent can
  change the script, because `scripts/**` and `.claude/**` are protected, and the in-run refusal of writes to itself covers the
  gap before `check` runs. That refusal is itself a pattern match.
- **D-007 (3).** The stage `tools` allow-list stays the control; the hook is a second one and does not replace it.
- **D-008.** This repository is a consumer pinned to its last release. The hook is not adopted here by this issue.
- **SECURITY-MODEL.** The text already says an agent's `.git/` write is refused "by the project's hook where one is
  installed"; the new wording must stay consistent with it. "A deny rule ... is a pattern match, not a sandbox" stays true.
- **CLAUDE.md.** Standard library only in `src/sdlc_engine/`; no project name, personal data or secret (enforced by
  `tests/test_guard_engine.py`); every `uses:` pinned by full SHA; a release only by merging a release PR, with no `v*` tag
  created, moved or pushed; protected paths changed by a person, never an agent.
- The script is read from the stage's checkout, which can be the issue branch. A person's commit there is trusted; an agent's
  change to it is stopped only by the protected paths.
- No conflict with an existing ADR was found, and none is superseded.

## Open questions

1. Does the template's `.github/sdlc-config.json` already list `scripts/**` and `.claude/**` as protected paths? If not, the
   exception does not hold and that is a blocker.
2. Which tests can the build stage write in this repository, given the protected list (`tests/test_guard_engine.py` is
   protected)? Does the person have to add the test file too?
3. A Bash write (`sed -i`, an interpreter, a redirect) can bypass a pattern match on the Write tool. What bar does the owner
   accept, and is it recorded as a residual risk in D-009?
4. Do `--output file`, `--output=file` and any short form get refused? Is it checked against the current permission rules?
5. How does the settings command turn a missing `python3` into exit 2 (a design point for the spec)?
6. Outside GitHub Actions (local use), how much looser may the guard be?
7. How is a person's trusted commit on an issue branch told apart from an earlier agent commit on the same branch?
