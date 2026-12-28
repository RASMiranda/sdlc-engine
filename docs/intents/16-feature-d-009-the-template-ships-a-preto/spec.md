# Spec: the template ships a PreToolUse guard hook (D-009)

Issue #16. Input: `intent.md` (accepted by the `agent:spec` label). Roles: product-owner (requirements, criteria),
stakeholder (scope and trade-offs).

## Who writes what

`template/**`, `CHANGELOG.md`, `pyproject.toml`, `docs/DECISIONS.md` and `docs/SECURITY-MODEL.md` are protected in this
repository. **A person writes those.** The build stage may write only `tests/**` (not `tests/test_guard_engine.py`), `src/**`
(not `release.py` or `project_check.py`), `docs/**` (not the two protected docs) and `README.md`.

| Part | Writer |
|---|---|
| `template/scripts/hooks/guard.py` (R1-R10) | person |
| PreToolUse entry in `template/.claude/settings.json` (R11-R13) | person |
| D-009 in `docs/DECISIONS.md`; exception paragraph in `docs/SECURITY-MODEL.md` (R17-R18) | person |
| `CHANGELOG.md` and `pyproject.toml` 0.2.3, by a release PR (R19) | person (D-005) |
| Mirror of settings entry in `tests/fixture-project/.claude/settings.json`; the fixture copy of the script | build stage |
| New test file(s) for the hook (R14-R16) | build stage |

## Requirements

Guard script (`template/scripts/hooks/guard.py`)

1. Standard library only; generic (no project name, handle, path or secret; `tests/test_guard_engine.py` must stay green).
2. Reads one JSON object from stdin (the PreToolUse payload). Empty, non-UTF-8, invalid JSON, a non-object, or a missing or
   non-string `tool_name` is refused: exit 2, a one-line reason on stderr, nothing on stdout.
3. Any uncaught exception inside the script exits 2 (the whole `main` is wrapped; `SystemExit` with another code is not
   possible from a handled path).
4. An allowed call exits 0. No other exit code is used for "refuse": exit 1 and others do not block a call.
5. "In GitHub Actions" means env `GITHUB_ACTIONS == "true"`. Outside it the guard applies only R2, R8 and R9 (input check, `--output`, `--no-index`; see Concern 6).
6. In Actions, refuse `Write`, `Edit`, `MultiEdit` and `NotebookEdit` whose target path (after resolving `..`, symlinks and a
   relative path against the payload `cwd`) is `scripts/hooks/guard.py`, anything under `.claude/`, or anything under `.git/`
   in the project root, or is outside the project root.
7. In Actions, refuse `Bash` commands that name those targets as a write destination: redirect (`>`, `>>`, `tee`), `sed -i`,
   `cp`/`mv`/`rm`/`ln`/`install`/`truncate`/`dd of=`, `git config`, `git checkout`/`restore` of them, or an interpreter
   (`python`, `python3`, `perl`, `ruby`, `node`, `sh -c`, `bash -c`) whose command text names them. Best effort, documented as
   a pattern match.
8. In Actions, refuse `Bash` whose command is `git diff` or `git log` with `--output`, `--output=<x>` or an unambiguous
   abbreviation git accepts (`--out`, `--outp`, `--outpu`, with or without `=`), anywhere in the arguments, including after
   `--` or another option and inside a quoted or `$(...)` form of the same command.
9. Refuse any `Bash` command using `git diff --no-index` (already denied by the settings; the hook repeats it).
10. A tool name the guard does not know is allowed (it is not a write); the guard never prints the payload, only the reason.

Settings entry (`template/.claude/settings.json`)

11. A `hooks.PreToolUse` entry with an empty or `*` matcher, so it runs on every tool call, whose command runs
    `python3 -I scripts/hooks/guard.py` from the project root (`$CLAUDE_PROJECT_DIR`, quoted).
12. The command turns every non-zero outcome into exit 2: a missing `python3` (127), a missing or unreadable script, a
    syntax error in the script, a signal, or any exit that is not 0. Only exit 0 passes. The wrapper is a shell
    one-liner (for example `python3 -I "$CLAUDE_PROJECT_DIR/scripts/hooks/guard.py" || exit 2`) and is itself tested.
13. The existing `permissions` block is unchanged; the stage `tools` allow-list stays the control (D-007 (3)).

Tests and fixture

14. Tests run the script as a subprocess (`python3 -I`, with `GITHUB_ACTIONS` set and unset): allowed calls, each refusal
    class in R6-R9, and unreadable input (empty, binary, malformed JSON, a list, missing `tool_name`).
15. Tests run the settings command as written in `settings.json` through `sh -c`, against a copy of the script that is
    missing, empty-but-invalid (syntax error), and raising; and with `python3` absent from `PATH`. Each exits 2.
16. `tests/fixture-project/.claude/` equals `template/.claude/` (existing test); a test asserts the template contains the
    script, the settings entry, and that the template config still lists `scripts/**` and `.claude/**` as protected.

Records and release (person)

17. D-009 in `docs/DECISIONS.md`: context, the four decisions from the issue, consequences (pattern match not a sandbox; a
    fix reaches a project only by copying; follow-up to run the hook from the pinned engine checkout), residual risk
    (Concern 3), and that it is the single exception to ADR-037 / D-001 "stages never execute repository code".
18. `docs/SECURITY-MODEL.md`: the exception, its reason (R6 plus protected paths) and the residual risk; the existing
    sentence "refused by the project's hook where one is installed" stays consistent.
19. `CHANGELOG.md` gets the entry under `[Unreleased]`; 0.2.3 is cut by a release PR (D-005). Not breaking.
20. `check-project` is unchanged and does not require the hook.

## Acceptance criteria

- **Given** a payload for `Write` to `docs/x.md`, **when** the script runs in Actions, **then** exit 0.
- **Given** `Write` to `scripts/hooks/guard.py`, `.claude/settings.json`, `.git/config`, `../x` or a symlink into them,
  **when** run with `GITHUB_ACTIONS=true`, **then** exit 2 with a reason; **and** with it unset, exit 0 for the same
  (Concern 6 decides).
- **Given** `Bash` `git diff --output=out.txt`, `git log --output out.txt`, `git diff --outp=x`, **when** run in Actions,
  **then** exit 2. `git diff HEAD~1` and `git log --oneline` exit 0.
- **Given** `Bash` `sed -i s/a/b/ .claude/settings.json` or `echo x >> .git/hooks/pre-commit`, **when** run in Actions,
  **then** exit 2.
- **Given** empty stdin, `not json`, `[]`, `{}` or invalid UTF-8, **when** the script runs, **then** exit 2.
- **Given** the settings command and no script file, a script with a syntax error, a script that raises, or no `python3`
  on `PATH`, **when** the command runs through `sh -c`, **then** exit 2 each time.
- **Given** the template, **when** its files are listed, **then** `scripts/hooks/guard.py` exists and the settings carry the
  PreToolUse entry and the unchanged permissions.
- **Given** the repository, **when** the guard test runs, **then** no project name, handle, email or phone is found.
- **Given** a project on 0.2.2 without the hook, **when** `check-project` runs, **then** it passes as before.

## Non-goals

- Running the hook from the pinned engine checkout (named follow-up). A `check-project` rule requiring the hook.
- Retrofitting existing projects or this repository (D-008: the engine is a consumer pinned to a release and does not adopt
  the hook here).
- A sandbox: no claim that Bash writes are impossible. Network, `Read` and secret-reading controls beyond R6-R9.
- Any breaking change, `v*` tag action, or change to a protected path by an agent.

## Concerns flagged (a person resolves; none is resolved here)

1. **ADR-037 / D-001 / CLAUDE.md "stages never execute repository code".** The hook is repository code run in the process
   that holds the tokens. D-009 must name itself the single exception. CLAUDE.md is protected, and it also says no
   `python` of anything in this tree, so a person should reword it for the hook (or accept the mismatch in writing).
2. **The exception holds only if `scripts/**` and `.claude/**` are protected.** Checked: the template config lists both and
   equals the built-in `sdlc.PROTECTED`. But a project that edited its own config, or a repository whose build `writes`
   include `scripts/**`, loses it, and `check-project` will not catch it (R20). Decide whether to add a rule later.
3. **Residual bypass of a pattern match.** Bash (`sed -i`, interpreters, `$(...)`, encoded commands, `git -c`, aliases,
   `GIT_EXTERNAL_DIFF`) can write around R7. The stages' Bash allow-list (`git status|diff|log`) is the real limit; the hook
   adds a second layer. The owner must accept this bar and have it recorded in D-009 and SECURITY-MODEL.
4. **Trust of the branch copy.** The script is read from the stage's checkout, which can be the issue branch. A person's
   commit is trusted; an earlier agent commit on the branch is stopped only by protected paths (checked on every stage), but
   nothing tells a person's commit from an agent's inside the hook (intent open question 7). Branch protection and the
   draft-PR review are the control; it does not need a hook change. Confirm.
5. **Hook cannot protect the first call.** `check` runs after the stage, and the hook before each call; a write made in the
   same stage before the hook loads is not possible, but a stale or missing hook means no guard (fail-closed on missing
   script only if the wrapper in R12 is present; a project that removes the settings entry gets nothing).
6. **Local use.** The issue speaks only about Actions. R5 applies only R2, R8 and R9 locally so a person's editor session is
   not blocked. Confirm or tighten.
6a. **Beyond the intent, for the owner to keep or cut:** refusing writes outside the project root (R6), the wide Bash
   pattern list (R7) and `--no-index` (R9). Each is cuttable without breaking the rest.
7. **`--output` on `git diff`/`git log` is untested against the current permission rules** (as the issue says). The spec
   makes the hook independent of that; the build/test stage cannot run it either. A person should check in a real run.
8. **Fixture/template sync.** Existing test requires `.claude/**` of the template to equal the fixture's. The person's
   template change and the build stage's fixture change must land in one PR, or CI is red in between. Also
   `test_the_template_has_every_file_the_adoption_steps_name` does not list the script; the build stage may add it.
9. **A fix reaches a project only by copy.** A hook bug found later leaves pinned projects exposed until they copy it. The
   follow-up should be scheduled; D-009 should say who tells consumers.
10. **No conflict with D-007, D-008, D-005** was found. D-008 point 4 (template is protected) is consistent with R-table.

## Test plan

- New `tests/test_template_guard_hook.py` (build stage; the guard test file itself is protected). Subprocess only, never
  imports the script: `subprocess.run(["python3", "-I", script], input=..., env=...)` with `GITHUB_ACTIONS` set and unset.
- Parametrised payload tables for R2, R6, R7, R8, R9, including symlink and `..` targets in a `tmp_path` project.
- Wrapper tests (R12, R15): read the `command` from the template `settings.json`, run through `sh -c` with
  `CLAUDE_PROJECT_DIR` pointing at a `tmp_path` copy; variants: script absent, syntax error, raising, `PATH` without
  `python3`. Assert exit 2 and that exit 0 only for a valid allowing script.
- Extend `tests/test_template.py` checks (R16) and keep `tests/fixture-project/.claude/` equal to `template/.claude/`.
- Existing suites unchanged: `tests/test_guard_engine.py`, `test_project_check.py` (R20), `test_self_adoption.py`.
- Not verified in the session: a real Actions run of the hook, the `--output` behaviour against the permission rules, and
  Claude Code's handling of a hook that exits with a code other than 2. A canary run in a consumer covers them.
- The build stage does not run the tests (CLAUDE.md); the `pytest` check on the PR is the evidence.
