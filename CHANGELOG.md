# Changelog

All notable changes to this project are recorded here. The format follows Keep a Changelog; versions follow Semantic
Versioning. A released tag is never moved: a fix is a new version.

## [Unreleased]

## [0.2.4] - 2026-12-30

### Changed
- The `intent`, `plan`, `build` and `review` stage tasks ask for stronger evidence (D-011): a recommended answer per open
  question; small end-to-end tasks, each with its criterion and check; tests that take expected values from the spec; the
  root cause of a defect; a review that checks the build report against the diff. Prompt wording only. Not BREAKING.
- This repository's own config raises the turn caps: intent 12 to 20 (D-010), spec 20 to 30, plan 25 to 35. An
  owner-directed session may change protected paths through a pull request (D-010). The template is unchanged.
- This repository's own caller pins the `v0.2.3` commit (D-008). The stage workflow and engine source are the same as
  at `v0.2.2`.

## [0.2.3] - 2026-12-28

### Added
- The template carries a PreToolUse guard hook, `scripts/hooks/guard.py` (standard library only, fail closed), and the
  `.claude/settings.json` entry that runs it (D-009). In GitHub Actions it refuses writes to itself, `.claude/`, `.git/`
  and outside the project. It is a pattern match, not a sandbox. Not BREAKING: `check-project` does not require it. An
  existing project copies both files by hand; a pin bump does not bring the hook or a later fix to it.
- This repository consumes its own released engine (D-008): `.github/workflows/sdlc.yml` pinned to the `v0.2.2` commit,
  `.github/sdlc-config.json`, agents, labels, issue forms, `REVIEW.md` and `CLAUDE.md`. Only OWNER starts a stage.
- `tests/test_self_adoption.py`, and a guard allowance for the engine's repository path in that caller workflow only.

### Changed
- `tests.yml` accepts `workflow_dispatch`, so the stage workflow can start it on an agent branch.
- `docs/SECURITY-MODEL.md` and `docs/CONFIG.md` describe the D-008 position. No engine code changed.

## [0.2.2] - 2026-12-01

### Added
- `config_version` 2, which adds the required `test.forbidden_commands`: the commands the build prompt tells the agent not to
  run, as a non-empty list of strings with no backtick, newline or edge space (D-007). The built-in default,
  `["python", "pytest", "pip"]`, renders the build prompt byte for byte as before. It is prompt wording only; the stage
  `tools` allow-list is what enforces.

### Changed
- The config version messages say "reads versions 1 and 2 only". `test` keys depend on the version: a version 1 file that
  has `forbidden_commands` fails as an unknown key, and a version 2 file without it fails as missing.

### Note
- Version 1 files are still read, so this is not BREAKING. A consumer moves to `config_version` 2 in the SAME pull request
  as its pin bump to 0.2.2: an engine at 0.2.1 rejects `2`.

## [0.2.1] - 2026-11-27

### Added
- `check-project` rule `triggers`: the caller's `on:` must have exactly one key, `issues`. Any other event
  (`workflow_dispatch`, `pull_request*`, `push`, `schedule`, ...) fails, one message per event (D-006).

### Changed
- `.github/workflows/release.yml` runs in one concurrency group, `release`, with `cancel-in-progress: false`: one release
  job at a time, and a running one is never cancelled (D-006).

### Note on v0.2.0
- v0.2.0 was tagged by the release workflow at 63c214c (the D-005 merge), not at ee3604d. It therefore also contains the
  release workflow and `release-notes` listed under Unreleased at that tag. The stage workflow is identical at both
  commits. Pin v0.2.0 as 63c214c9aa9d2226ab6c107d843932d520fd664f.

## [0.2.0] - 2026-11-27

The stage workflow is callable from another repository (D-004). **BREAKING**: read the two notes below before bumping a pin.

### BREAKING
- `config_version` is required in `.github/sdlc-config.json` and must be `1`. A file without it, or with another value, now
  stops the run. The config change and the pin bump must be in the SAME pull request: an engine without `config_version` support rejects
  the key as unknown, and this engine rejects a file without it.
- The stage workflow is no longer callable from a repository that carries its own `src/`: it now loads the engine from its own
  repository and commit (`job.workflow_repository` at `job.workflow_sha`) into `engine/`, and the project config from the
  caller's trigger commit into `project-config/`, instead of reading `src` and `.github/sdlc-config.json` from the caller's
  workspace. The folders `engine/` and `project-config/` are now reserved in the caller's workspace (D-004).

### Added
- `python -m sdlc_engine check-project --root DIR`: checks the config, the roles, the caller workflow, the pin and the secrets
  of a consumer project (see `docs/CONFIG.md`). Standard library only, no network.
- A verify step after every engine checkout fails the job unless the checkout is exactly `job.workflow_sha`, and writes that
  commit to the job summary. There is no `engine_sha` input. On a failed verification the step removes `engine/`, so later
  steps cannot run an unverified checkout.
- `check-project` rule `reserved`: fails when `engine` or `project-config` exists in the project root.

### Changed
- `decide` and the budget gate run `PYTHONPATH="$TRUSTED_SRC" python -P` on the engine checkout, with `--config "$SDLC_CONFIG"`.
  Every engine call reads the config from `$SDLC_CONFIG`; the `$TRUSTED_SRC/../.github/sdlc-config.json` form is gone.
- Each trusted load is five steps (clear, engine checkout, verify, config checkout, use it) and there are four loads: one before
  `decide`, one before the agent, and one after each agent run. Permissions, triggers, tools, model and token handling are as before.

## [0.1.0] - 2026-11-27

Initial extraction from career-ai@a2422d8b2512b3065c3f68a7bddc470006a7d22c.

### Added
- The `sdlc_engine` package (standard library only), copied from career-ai at that commit, with `--version` read from
  `pyproject.toml`. No project name appears in the code or its strings.
- `.github/workflows/sdlc-stage.yml`, the reusable stage workflow, copied as it was. The only change is the committer name,
  now `sdlc-engine-bot` (see D-003). Making it callable from another repository is a later step.
- The engine's tests and golden files. Tests that read a project's files now read `tests/fixture-project/`.
- `template/`, the files a new project copies: caller workflow, config skeleton, labels, issue forms, pull request template,
  CODEOWNERS, agents, settings, review rules.
- A guard test that fails when a tracked file holds a project name, a maintainer handle, an email address or a phone number
  outside an explicit allow-list.
- `tests.yml` with read-only permissions and every third-party action pinned by full commit SHA.
- `README.md`, `SECURITY.md`, `docs/CONFIG.md`, `docs/SECURITY-MODEL.md`, `docs/DECISIONS.md`.
