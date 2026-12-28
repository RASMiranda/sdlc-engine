# Plan: the template ships a PreToolUse guard hook (D-009)

Issue #16. Input: `spec.md` and the owner's decisions on its concerns (CLAUDE.md is not reworded; keep R6, R7, R9; the
pattern-match bar is accepted and recorded in D-009; outside Actions only R2, R8 and R9 apply). Roles: tech-lead, scrum-master.

## Size (scrum master)

Medium: about 6 to 8 files, 300 to 400 lines, most of it tests. **One feature PR, then a separate release PR (D-005).**

- **PR 1 (this issue's PR).** A person first commits the protected parts to the issue branch; the build stage then adds the
  tests on top. Both must land together, because `tests/test_template.py` requires `tests/fixture-project/.claude/` to equal
  `template/.claude/`. Squash-merge keeps main green.
- **PR 2 (release, person).** `pyproject.toml` 0.2.3 and the CHANGELOG entry moved under `## [0.2.3]`. Not breaking.

## Who writes what

| Part | Writer |
|---|---|
| `template/scripts/hooks/guard.py` (R1-R10); PreToolUse entry in `template/.claude/settings.json` (R11-R13) | **person**, first |
| D-009 in `docs/DECISIONS.md`; exception paragraph in `docs/SECURITY-MODEL.md` (R17, R18); CHANGELOG `[Unreleased]` entry | **person** |
| `pyproject.toml` 0.2.3 and CHANGELOG heading (R19) | **person**, release PR |
| Mirror of the settings entry in `tests/fixture-project/.claude/settings.json` | build stage, **after** the person's commit, byte for byte |
| New `tests/test_template_guard_hook.py`; additions to `tests/test_template.py` | build stage |

## Files that change (and why)

- `template/scripts/hooks/guard.py` (person): the guard; stdlib only, fail closed, exit 2 to refuse.
- `template/.claude/settings.json` (person): `hooks.PreToolUse`, matcher `*`, command `python3 -I "$CLAUDE_PROJECT_DIR/scripts/hooks/guard.py" || exit 2`
  or equivalent. `permissions` unchanged.
- `tests/fixture-project/.claude/settings.json` (build): copy of the template file, so the existing equality test passes.
  No fixture copy of the script: the tests run the template script directly (less drift, less to review).
- `tests/test_template_guard_hook.py` (new, build): subprocess tests of the script and of the settings command.
- `tests/test_template.py` (build): add `scripts/hooks/guard.py` to the expected file set of
  `test_the_template_has_every_file_the_adoption_steps_name`; assert the PreToolUse entry, unchanged permissions, and that the
  template config still protects `scripts/**` and `.claude/**` (R16).
- `docs/DECISIONS.md`, `docs/SECURITY-MODEL.md`, `CHANGELOG.md`, `pyproject.toml` (person): D-009, the one exception, 0.2.3.
- Not changed: `check-project` (R20), `CLAUDE.md`, `src/**`, this repository's own `.claude/`.

## Order of work

1. Person: commit the script, the settings entry, D-009, the SECURITY-MODEL paragraph and the CHANGELOG line to the issue branch.
2. Build: write the tests first (below); they fail until step 1 is on the branch, which is the proof they test something.
3. Build: copy `template/.claude/settings.json` verbatim to the fixture. Never re-serialise the JSON.
4. Build: extend `tests/test_template.py`.
5. CI `pytest` on the PR is the evidence (the build stage does not run tests, CLAUDE.md).
6. After merge: person opens the release PR for 0.2.3; then a canary run in a consumer.

## Risks

- **ADR conflict, flagged not resolved.** The hook is repository code run in the token-holding process: it conflicts with
  ADR-037, D-001 and CLAUDE.md ("no `python` of anything in this tree"). The owner decided D-009 and SECURITY-MODEL name it the
  single exception and CLAUDE.md stays as is. The tension stays visible to the person writing D-009.
- **Template/fixture sync.** The equality test is one-way (template to fixture). If the build stage starts before the person's
  commit, or the bytes differ, CI is red.
- **Pattern match, not a sandbox.** Bash can write around R7 (`sed -i`, interpreters, `$(...)`, `git -c`, aliases,
  `GIT_EXTERNAL_DIFF`). Accepted by the owner; the stage Bash allow-list is the real limit. Record as residual risk in D-009.
- **Exit codes.** Only exit 2 blocks a call, so the wrapper must turn 127, syntax errors, signals and any non-zero into 2.
- **Unverified in a session:** `--output` against the permission rules, the hook in a real Actions run, and how Claude Code
  treats other exit codes. A canary run in a consumer covers them.
- **Protection assumption.** The exception holds only while `scripts/**` and `.claude/**` stay protected; `check-project`
  does not check it (R20). A test pins the template config only.
- **A fix reaches a project only by copy** (Concern 9); follow-up: run the hook from the pinned engine checkout.
- **Test environment.** The "no `python3`" case needs a `PATH` of an empty temp dir holding only a `sh` symlink.
- **Banned text.** New tests and payloads must pass `tests/test_guard_engine.py`: neutral paths, no names, emails or phones.

## Proof

Tests to write first, in `tests/test_template_guard_hook.py`. They are subprocess only and never import the script. They run
`python3 -I <template script>` with `GITHUB_ACTIONS` set to `true` and unset, and `CLAUDE_PROJECT_DIR` in a `tmp_path` project.

1. Unreadable input (R2): empty, invalid UTF-8, `not json`, `[]`, `{}`, `tool_name` not a string; exit 2, one stderr line, empty stdout.
2. Allowed (R4, R10): `Write` to `docs/x.md`, `Bash git diff HEAD~1`, `git log --oneline`, an unknown tool; exit 0.
3. Write targets in Actions (R6): `scripts/hooks/guard.py`, `.claude/settings.json`, `.git/config`, `../x`, a symlink into
   them, a relative path against `cwd`, for Write/Edit/MultiEdit/NotebookEdit; exit 2. Same calls with `GITHUB_ACTIONS` unset: exit 0.
4. Bash write patterns in Actions (R7): `sed -i s/a/b/ .claude/settings.json`, `echo x >> .git/hooks/pre-commit`, `tee`, `cp`,
   `mv`, `rm`, `git config`, an interpreter naming the target; exit 2.
5. `--output` (R8): `git diff --output=out.txt`, `git log --output out.txt`, `--out`, `--outp=x`, after `--`, inside `$(...)`;
   exit 2 in Actions. `--no-index` (R9): exit 2 with and without Actions.
6. Internal failure (R3): force an exception in a temp copy of the script; exit 2.
7. Wrapper (R12, R15): read `command` from the template `settings.json` and run through `sh -c` against a temp copy with the
   script missing, with a syntax error, raising, and `PATH` without `python3`; each exit 2. A valid allowing script exits 0.

Checks that must stay green: `tests/test_template.py` (extended, R16), `tests/test_guard_engine.py`,
`tests/test_project_check.py` (R20), `tests/test_self_adoption.py`. Run by the PR's `pytest` check, not by a stage.

## Tasks

- [ ] (person) Commit `template/scripts/hooks/guard.py` and the PreToolUse entry to the issue branch
- [ ] (person) Write D-009 (with residual risk and the single exception to ADR-037 / D-001) and the SECURITY-MODEL paragraph
- [ ] (person) Add the CHANGELOG `[Unreleased]` entry
- [ ] (build) Write `tests/test_template_guard_hook.py` (items 1 to 7 above), tests first
- [ ] (build) Copy `template/.claude/settings.json` byte for byte to `tests/fixture-project/.claude/settings.json`
- [ ] (build) Extend `tests/test_template.py` (script in expected files, hook entry, permissions unchanged, protected paths)
- [ ] (build) Check new files hold no name, handle, email or phone
- [ ] (person) After merge: release PR for 0.2.3 (`pyproject.toml`, CHANGELOG heading), then a canary run in a consumer
- [ ] (follow-up intents) Run the hook from the pinned engine checkout; decide how consumers learn of hook fixes
