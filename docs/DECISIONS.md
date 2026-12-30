# Decisions

Decisions about this repository, newest last. A decision is never edited after it is merged; a later one supersedes it.

## D-001: Engine extraction from career-ai (2026-11-27, Bangkok)

Source: career-ai ADR-082, "The SDLC engine moves to a shared public repo, sdlc-engine (S3)". Extracted at career-ai@a2422d8b2512b3065c3f68a7bddc470006a7d22c.

Context. The agentic SDLC (engine, reusable stage workflow, goldens; career-ai ADR-064 to ADR-068 and ADR-073 to ADR-077) lived inside career-ai. A second project, motion-blueprint-app (a public JavaScript PWA with npm tests), will use the same workflow. A third repository that holds personal data stays out on purpose: the agents can read a whole repository they run in (non-negotiables 1 and 2).

Decision.

* (a) A public repository, RASMiranda/sdlc-engine, holds the stdlib-only engine, the reusable workflow `sdlc-stage.yml`, `template/` for new projects and the docs.
* (b) Each project keeps a thin caller `sdlc.yml`, `.github/sdlc-config.json` (with `config_version`), its agents, labels, `REVIEW.md` and CODEOWNERS.
* (c) A project pins the engine by the full 40-hex commit SHA of a release, with a `# vX.Y.Z` comment; never `@main`, never a tag.
* (d) Releases follow SemVer, 0.y.z until 1.0. A breaking change bumps the minor and says BREAKING in `CHANGELOG.md`. Tags `vX.Y.Z` are annotated and protected by a tag ruleset.
* (e) Licence: MIT, matching motion-blueprint-app.
* (f) One `CLAUDE_CODE_OAUTH_TOKEN` per project repository. The Pro quota is shared and each budget gate counts only its own repository.
* (g) A bump is a PR in the project (Dependabot or by hand), a protected-path PR merged by a human, followed by a canary intent run. Rollback is a revert.
* (h) The engine repository is locked down harder than the projects: rulesets on main and on tags, read-only Actions permissions, no secrets, immutable releases (see D-002).
* (i) A `check-project` command compares the pin and the `config_version`; the running workflow verifies its own commit.

Consequences.

* An engine fix reaches a project only through a bump PR, so a fix is two merges per project. Every project can lag; `check-project` reports it.
* A compromised engine repository reaches every consumer's token, which is why (c) and (h) exist.
* Not verified when decided: whether Dependabot bumps a SHA-pinned reusable-workflow reference, and how a called workflow learns its own commit (a spike measures it before the cross-repo step). Immutable releases were available on this plan (D-002).

## D-002: Engine repo lock-down (2026-11-27, Bangkok)

Context. A compromised sdlc-engine reaches every consumer's token (career-ai, motion-blueprint-app), so the engine repo is protected more strictly than the consumers. Repo: RASMiranda/sdlc-engine, public, MIT licence (s3a). It was created with only a LICENSE commit, with no README, so the first PR adds the rest.
Decision. Six settings applied and confirmed on the settings pages:

1. Branch ruleset `protect-main`: PR required, 1 approval, Code Owners review, stale approvals dismissed, no force push, no deletion. Bypass is Repository admin, for pull requests only. The required CI check is added after the first CI run.
2. Tag ruleset on `v*`: restrict updates and deletions, with an empty bypass list, so a released tag can never move.
3. Actions: workflow permissions read-only, approval required for all external contributors' fork PRs, Actions cannot create or approve PRs.
4. Code security: secret scanning, push protection, Dependabot alerts and security updates, private vulnerability reporting.
5. Immutable releases: enabled.
6. No secrets and no variables at repo, environment, Dependabot or Codespaces level; no org-level secret or variable is shared with this repo.

Consequences.

* Releases are cut only via human-merged PRs plus a new `v*` tag; fixing a bad release means a new version, never a moved tag (non-negotiable 3).
* Admin bypass is PR-only, so there is no direct push to main.
* The tag ruleset itself is still editable by admins; this is a residual risk, mitigated by the ruleset-change audit trail.
* The engine holds no secrets, and consumers pass theirs by name (non-negotiable 4).
* Follow-ups: add CODEOWNERS in the first PR, add the required check after the first CI run, and add the guard test for non-negotiable 1.

## D-003: Neutral committer name and two exact-match email exceptions (2026-11-27, Bangkok)

Context. Before the first build, a scan of the copied `sdlc-stage.yml` and the engine's tests found strings the guard test
bans: the committer name `career-ai-sdlc` (a project name), the Co-Authored-By trailer address `noreply@anthropic.com`, and
the GitHub Actions bot committer address `41898282+github-actions[bot]@users.noreply.github.com`. The tests also held
sample paths, sample email addresses and one sample phone number, used to exercise the engine's own scanner. The first scan
named the first two; the third was found while the guard was written, because the guard's email pattern counts a bracketed
local part such as `[bot]`.

Decision.

1. The committer name in the engine's copy of `sdlc-stage.yml` is `sdlc-engine-bot`. `tests/golden/sdlc-steps.txt` is
   regenerated; it differs from its source only on that line. The fixture config carries the same name, so the test that
   keeps the config equal to the workflow text still holds. The source repository and its config are untouched.
2. The guard allows exactly two email literals, in any file, compared whole: `noreply@anthropic.com` and the bot committer
   address above. Every other email stays banned, including any other `anthropic.com` address and any gmail address; tests
   prove it. The maintainer approved the second literal on 2026-11-27 after the first scan.
3. Under `tests/` only, the RFC 2606 domains `example.com`, `example.org` and `example.net`, and any name beneath them, are
   allowed in sample addresses. The engine's scanner treats an address on a name that starts with `example.` as a placeholder,
   so a sample that it must flag as real has to sit beneath a reserved domain, not on it.
4. No exception is made for phone numbers. The one sample number the engine's scanner tests need, and the one `.test`
   placeholder address, are built from two string parts in `tests/test_sdlc.py`. They are fictional.
5. Test data that named the source project (`src/<project>/...` sample paths, a handle in a comment-author sample, the
   project's credential shape, its prompt text in the goldens) now uses neutral values. Assertions are unchanged.

Consequences.

* Step f (making the stage workflow callable from a consumer) must handle the committer-name change. A consumer's
  `git_identity.name` must equal the workflow's name, so each consumer's config and its own tests change from the old name
  to `sdlc-engine-bot`, and the authorship of agent commits in that consumer changes at the same time.
* The two email literals are a standing exception. A third needs a new decision.
* The goldens are rendered from the fixture project, not from a real project's config. A consumer that wants its own prompt
  text pinned byte for byte keeps its own golden files.

## D-004: The stage workflow becomes callable from another repository (2026-11-27, Bangkok)

Context. Step f of the extraction (D-001). The stage workflow loaded the engine with `PYTHONPATH=src` for `decide` and the budget
gate, and from a `trusted/` checkout of the caller's trigger commit afterwards, so it only worked in a repository that carries
its own `src/` and config. A consumer has neither. A spike measured that `${{ job.workflow_repository }}` and
`${{ job.workflow_sha }}` are available in a step's `with:`, are the called workflow's own repository and commit, and need no
`id-token` permission.

Decision.

1. **Engine code** comes from `actions/checkout@v7` with `repository: ${{ job.workflow_repository }}`, `ref: ${{ job.workflow_sha }}`,
   `path: engine`, `sparse-checkout: src`, `persist-credentials: false`. This is done before `decide` (a new first load) and in the
   three existing loads. `TRUSTED_SRC` is `$GITHUB_WORKSPACE/engine/src`.
2. **No `engine_sha` input.** The engine version is the consumer's pinned `uses:` line, nothing else.
3. **Verified at run time.** After every engine checkout a step fails the job unless `git -C engine rev-parse HEAD` equals
   `job.workflow_sha`; both values reach it through `env` and it writes the sha to the job summary.
4. **Project config** comes from a sparse checkout of the caller at `github.sha` (the default branch's commit for an issue event)
   into `project-config/`, in every load. `SDLC_CONFIG` is exported by the same step as `TRUSTED_SRC`; every `--config` is
   `"$SDLC_CONFIG"`. Nothing reads config from the workspace root or the agent's branch. That checkout also sets
   `sparse-checkout-cone-mode: false`, so the one file is matched as a file and not as a cone directory.
5. **decide and budget** moved onto the engine checkout: `PYTHONPATH="$TRUSTED_SRC" python -P`, as every other step already ran.
6. **`check-project`** (`python -m sdlc_engine check-project --root DIR`, standard library only, in `src/sdlc_engine/project_check.py`):
   the config validates (the engine's own validator, so no second key list) at `config_version` 1; every stage role has its
   agent file; the caller's label and association lists and `on.issues.types` equal the config and the engine's constant;
   the stage job's `uses:` is this repository's stage workflow at a 40-lowercase-hex sha; the call passes
   `CLAUDE_CODE_OAUTH_TOKEN` by name and nothing else (`secrets: inherit` fails). It compares no engine input. PyYAML is a test
   dependency, so the caller file is read by a small reader for the YAML subset a caller uses; anything outside it fails.
7. **`config_version` 1** is required in `.github/sdlc-config.json`; `config.load` stops the run on a missing or unknown version.
   The template and the fixture carry it.
8. `tests/test_guard_engine.py` allows the literal of this repository's own path in `src/sdlc_engine/project_check.py`, and nowhere
   else under `src/` or `tests/`: the pin rule has to name the one repository it accepts.

Consequences.

* The config change (adding `config_version`) and the pin bump must be in the SAME pull request, because an engine without
  `config_version` support rejects the key as unknown and this engine rejects a file without it.
* A failed engine verification removes `engine/` so later steps cannot run an unverified checkout.
* `check-project` fails on a tracked or untracked `engine/` or `project-config/` folder (rule `reserved`).
* BREAKING: a project's config needs `config_version`, and the workflow cannot be called from a repository whose own `src/` it
  would have used. `engine/` and `project-config/` are reserved folder names in the caller's workspace.
* `permissions`, triggers, concurrency, tool lists, the model, token handling and the deny rules are unchanged. `id-token: write`
  stays at job level for claude-code-action; nothing else gains it.
* A bump PR in a consumer can run `check-project` against the new pin before merging.
* The engine's own CI is not a consumer: `check-project` fails the checked-in fixture on the pin rule, by design (it uses `./`).
* Not verified: `job.workflow_*` inside a real cross-repo call, covered by the first canary. Also not verified, because there was no
  network: `sparse-checkout-cone-mode: false` with a single file path in `actions/checkout`; the canary covers it. Each is covered
  by the verify step or by a failed `--config` (a missing config file stops the run), so a wrong guess stops a run rather than running other code.

## D-005: A release is cut by merging a release PR; a workflow tags and publishes it (2026-11-27, Bangkok)

Context. D-001 (d) says releases are annotated `vX.Y.Z` tags behind a tag ruleset, cut after a human-merged PR. Cutting
v0.2.0 showed the gap: the agent session can push its own branch but not a tag (its egress proxy answers 403), so the
tag and the release were left to a manual step in the GitHub UI, where the target commit is easy to get wrong.

Decision.

1. `.github/workflows/release.yml` runs on `push` to `main` that changes `CHANGELOG.md`, and on nothing else (no
   `workflow_dispatch`, no `pull_request*`). Workflow `permissions: {}`; one job with `contents: write` only.
2. It checks out the pushed commit (`persist-credentials: false`) and runs `python -P -m sdlc_engine release-notes` from
   it. That command reads the top `## [X.Y.Z] - YYYY-MM-DD` section (not `[Unreleased]`), and fails red, tagging nothing,
   when there is no such section, the version is not SemVer, the date is not real, the version differs from
   `pyproject.toml` or from `engine_version()`, or the notes are empty.
3. If `vX.Y.Z` already exists on the remote, the job stops green ("already released"). An existing tag is never moved,
   re-pointed or deleted; a fix is a new version.
4. Otherwise it creates the annotated tag `vX.Y.Z` on `$GITHUB_SHA`, pushes only that tag, and runs
   `gh release create vX.Y.Z --verify-tag --notes-file notes.md`. The token is in those two steps' `env` only. The version
   and the sha reach the scripts through `env`, never as `${{ }}` in run text. Every action is pinned by full SHA.
5. Who can cut a release: whoever can get a release PR merged into `main`, which the `protect-main` ruleset limits to a
   PR with a code owner's approval (D-002). No person and no agent pushes a release tag by hand.

Consequences.

* A release PR moves the `[Unreleased]` entries under a new `## [X.Y.Z] - YYYY-MM-DD` heading and bumps
  `pyproject.toml` (and the version test) in the same PR. Merging it is the release.
* Any later PR that edits `CHANGELOG.md` re-runs the job, which finds the tag and stops green.
* The tag ruleset must let the GitHub Actions app create `v*` tags while update and deletion stay restricted. Its creation
  rule is unticked today, so this should hold.
* v0.2.0: no tag exists yet. If this workflow merges before `v0.2.0` is created by hand on `ee3604d`, the workflow tags the
  merge commit of the workflow PR as `v0.2.0` instead.
* Not verified (no workflow runs from the session): that job-level `contents: write` is honoured under the repository's
  read-only default, and that the tag ruleset admits the Actions app's tag creation. The first release run shows both.

## D-006: v0.2.0 stays at 63c214c; callers are issue-triggered only; one release job at a time (2026-11-27, Bangkok)

Context. v0.2.0 was meant to sit on ee3604d, the 0.2.0 release commit. The agent session could not push a tag, and the tag
was not created by hand before the D-005 workflow PR merged. That merge changed `CHANGELOG.md` while the top section was
still the untagged `[0.2.0]`, so the release workflow did exactly what D-005 says: it tagged the merge commit, 63c214c, as
v0.2.0 and published an immutable release. Separately, `check-project` checked the caller's `on.issues.types` but not
whether other events were also listed, and two release runs could start close together.

Decision.

1. **v0.2.0 stays at 63c214c9aa9d2226ab6c107d843932d520fd664f.** It is not moved, re-created or deleted (D-001 d, D-002); the
   tag ruleset and the immutable release would refuse it anyway. At that commit v0.2.0 also contains the release workflow
   and `release-notes`, which its changelog lists under Unreleased. The stage workflow is byte-identical at ee3604d and
   63c214c, so a consumer gets the same stage behaviour from either; a consumer pins v0.2.0 as 63c214c.
2. **`check-project` rule `triggers`.** The caller's `on:` must be a mapping with exactly one key, `issues`. Any other key
   is one failure, named. The caller's job `if` and `decide` vet issue events only; another trigger
   (`workflow_dispatch`, `pull_request_target`, `push`, `schedule`, ...) would start a job that holds write permissions
   and the OAuth secret on input nothing here checks.
3. **`release.yml` concurrency.** `concurrency: {group: release, cancel-in-progress: false}` at workflow level: one release
   job at a time, and a running one is never cancelled between its tag and its release.
4. **0.2.1** carries both, released by merging its release PR (D-005).

Consequences.

* The rule for the next release: create no tag by hand, and keep a release PR the only change that adds a versioned
  section on top of `CHANGELOG.md`. Merging any `CHANGELOG.md` change while the top section is untagged releases that
  commit.
* GitHub keeps at most one pending run per concurrency group: if a third release run queues while one runs and one waits,
  the waiting one is replaced. Each run reads the changelog at its own commit and skips a version already tagged, so a
  replaced run releases nothing that a later run does not; the later run tags its own commit.
* A consumer whose caller lists another event next to `issues` fails `check-project` from 0.2.1 on. The template and the
  fixture callers are issue-only.
* Not verified (no workflow run from the session): the concurrency group's behaviour on two close pushes.

## D-007: config_version 2: test wording moves into config (2026-12-01, Bangkok)

Context. The build prompt told every project "Do not run `python`, `pytest` or `pip`". That is one language's wording in a
shared engine (S3 step i). A JavaScript or Java consumer needs its own list.

Decision.
1. `.github/sdlc-config.json` at `config_version` 2 carries `test.forbidden_commands`: a required, non-empty list of
   non-empty strings, none with a backtick or newline. The build prompt renders it as "Do not run `a`, `b` or `c`."
2. The engine reads `config_version` 1 and 2. A v1 file has no `forbidden_commands` (the key is an error there) and gets the
   built-in default `python`, `pytest`, `pip`, which renders byte-identically to 0.2.1. Any other version stops the run
   and fails check-project, as before.
3. The list is prompt wording, not a control. What stops a stage executing repository code is the stage `tools`
   allow-list (non-negotiable 5); editing the list cannot loosen it.
4. The template and the fixture move to v2. Released as 0.2.2 (not breaking: v1 is still read).

Consequences.
* A consumer moves to v2 in the same PR as the pin bump to 0.2.2 or later: 0.2.1 rejects `config_version` 2.
* The `pytest` check name in TESTING_LINE, TESTS_NOTE and the release task is still built in. `test.check_name` is not read at
  run time; wiring it needs a workflow change (the report step calls `tests_note` without `--config`). Separate change.
* Not verified: no workflow run from the session; `release.yml` on this merge shows the tag path again.

## D-008: The engine consumes its own last release (2026-12-08, Bangkok)

Context. Engine changes are built by hand while consumers use the agentic SDLC. D-002 (3) and (6) forbid secrets, variables and Actions-created pull requests in this repository, all of which self-adoption needs.

Decision.
1. This repository is a consumer, pinned by full SHA to a released version, never `./` or main.
2. Supersedes D-002 (6): one repository secret, CLAUDE_CODE_OAUTH_TOKEN, used only by this repository, and the budget variables. Supersedes D-002 (3) on one point: Actions may create pull requests. Default permissions stay read-only.
3. Only OWNER issues and write-access labels start a stage.
4. Engine source is writable by the build stage, except release.py and project_check.py. Workflows, template, guard test, changelog and version stay protected.
5. Self-adoption does not count towards the 1.0 criterion of two projects.

Consequences.
* Residual risk: the stage job holds contents: write and the agent process holds the token (SECURITY-MODEL). Main is protected and released tags cannot move, but a NEW v* tag or release could be created. Every consumer bump must check that the pinned SHA is on main.
* A change to src/sdlc_engine is tiered below HIGH by the review; the code owner still reviews it.
* The engine runs one release behind itself. A self-bump is a protected-path PR plus a canary; rollback is a revert.
* A third consumer draws on the same Pro quota.

## D-009: The template ships a PreToolUse guard hook (2026-12-28, Bangkok)

Context. The template's `.claude/settings.json` had permissions only, so a project built from it lacked the guard that the
source project has. A hook is a repository file that runs on every tool call, in the process that holds the token.

Decision.
1. The template carries `scripts/hooks/guard.py` (standard library only, generic, fail closed) and a PreToolUse entry
   that runs it with `python3 -I`. Any other exit of that command, a missing `python3` included, becomes exit 2.
2. It is the one repository file a stage executes, and the single exception to "stages never execute repository code"
   (D-001, ADR-037). This is allowed only because no agent may change it: `scripts/**` and `.claude/**` are protected
   paths, and in GitHub Actions the hook also refuses writes to itself, `.claude/` and `.git/` during the run. `CLAUDE.md`
   is not reworded.
3. The script is read from the stage's checkout, which can be the issue branch. Protected paths keep agent changes out
   of it; a person's commit on that branch is trusted.
4. `check-project` does not require the hook. Existing projects copy it by hand. Released as 0.2.3, not breaking.
5. In GitHub Actions it also refuses writes outside the project, shell commands that look like a write to the guarded
   files, `git --output` and `git diff --no-index`. Elsewhere it only checks its input, `--output` and `--no-index`.

Consequences.
* The hook is a pattern match, not a sandbox.
* Residual risk, accepted by the owner: a shell command can be written so that the patterns miss it (an alias, an encoded
  command, an indirect path). The stage `tools` allow-list is the real limit (D-007); the hook is a second layer.
* The exception holds only while a project keeps `scripts/**` and `.claude/**` protected; `check-project` does not check it.
* A fix to the hook does not reach a project through a pin bump; each project copies it. Not decided: how projects learn
  of a fix.
* Follow-up: run the hook from the pinned engine checkout instead of the project's tree, which also covers projects
  that do not copy it.
* Not verified: a real Actions run of the hook, and `--output` against the permission rules. A canary run covers them.

## D-010: An owner-directed session may change protected paths; a higher intent turn cap (2026-12-29, Bangkok)

Context. `CLAUDE.md` said a person changes protected paths, never an agent, so the owner had to hand-edit even a one-line
change asked for in a session. Separately, the intent stage for issue #22 failed twice on its turn cap (14 and 16 turns
against 12), so nothing was committed.

Decision.
1. An interactive agent session may change a protected path when the owner asks for that change in the session. It goes
   through a pull request that a person merges; the session does not merge it.
2. `sdlc` workflow stages are unchanged: `protected_paths` and the engine's check still reject any write to them.
3. `stages.intent.turns` is 20 in this repository's config. The template keeps 12.

Consequences.
* Point 1 is a written rule, not an enforced one. The controls are the branch ruleset and the person who merges, who must
  read a session's protected-path diff as they would anyone's.
* A higher cap lets an intent run use more of the shared quota; the agent-minute caps still apply.

## D-011: The stage tasks ask for stronger evidence (2026-12-30, Bangkok)

Context. Public agent-skill collections were reviewed for practices the engine's stages could adopt (issue #22). Stages
have no network and execute no repository code, and all consumers share one quota.

Decision. The `intent`, `plan`, `build` and `review` tasks gain wording: a recommendation per open question; end-to-end
slices with a criterion and a check per task; public-interface tests with spec-derived expectations and a per-test failing
behaviour; a root cause with path and line for a defect; the review treats the build report as a claim and reports a test
that passes without the change as IMPORTANT. Prompt text only: no config key, workflow, permission, tool, turn cap or model
changes; `config_version` stays. Not adopted: third-party skills in a stage, auto-merge, multi-model panels, an agent-kept
wiki.

Consequences.
* Known limit: nothing measures whether the wording improves stage output.
* It reaches a repository's stages only after release 0.2.4 and a pin bump (D-008).
