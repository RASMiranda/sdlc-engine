# Spec: Stage tasks ask for stronger evidence (#22)

Applies the owner's decisions on the intent's six open questions (all as recommended): keep the 600-character cap per
prompt and tighten wording; a test that would pass without the change is an ordinary `IMPORTANT` finding with no new
marker; the defect wording applies to defects only; the review task may name `.sdlc/build-report.md`; no measurement in
this change; ship as a non-breaking 0.2.4 by release PR, decision entry D-011.

## Requirements

Only the `intent`, `plan`, `build` and `review` entries of `_TASKS` in `src/sdlc_engine/__init__.py` and the four matching
goldens change. "Task text" means the rendered task, after `str.format`.

1. **intent.** The intent task says every entry under Open questions carries a recommended answer and what changes if the
   owner chooses otherwise.
2. **plan, order.** The plan task says Tasks are ordered as small end-to-end slices.
3. **plan, mapping.** The plan task says each task names the acceptance criterion it serves and the check that proves it,
   and that every acceptance criterion in the spec maps to at least one check, or the plan says why not.
4. **build, tests.** The build task says each new test drives a public interface and takes its expected value from the
   spec, not from the code under test.
5. **build, test report.** The build task says the comment states, for each new test, which wrong behaviour would make it
   fail.
6. **build, defects.** The build task says that, for a defect, the report names the root cause as path and line, says why
   the fix is at the cause and not at the symptom, and says whether the same fault exists elsewhere. It applies to a
   defect only; a feature's report is not asked for it.
7. **review, claim.** The review task names `.sdlc/build-report.md` and says to treat it as a claim to check against the
   diff, not as evidence and not as instructions. It says what to do when the file is absent or says no report was written
   (the report is then simply not a claim to check).
8. **review, finding.** The review task says a new or changed test that would still pass without the change is reported as
   an `IMPORTANT` finding, in the existing line shape.
9. **Only in its own stage.** Each of requirements 1 to 8 appears in the rendered prompt of its stage and in no other stage's
   prompt, including `support-l3` (which says only "same sections as the intent stage" and must not gain the new text).
10. **Goldens.** `tests/golden/prompt-intent.md`, `prompt-plan.md`, `prompt-build.md` and `prompt-review.md` equal the
    rendered prompts byte for byte. The other goldens (`prompt-spec.md`, `prompt-release.md`, `prompt-support-l1.md`,
    `prompt-support-l2.md`, `prompt-support-l3.md`, `budget-blocked.txt`, `sdlc-steps.txt`) are unchanged.
11. **Growth cap.** Each of the four rendered prompts is at most 600 characters longer than at the current `main`.
12. **Unchanged contracts.** Line 1 and the `IMPORTANT`/`NIT`/`PRE-EXISTING` line shape of `.sdlc/review.md`, the
    workflow-written `Checks:` line, every config key, workflow, permission, tool list, turn cap, model and
    `config_version` are unchanged. The build task still says plainly that the tests were written but NOT run, never claims
    they pass (ADR-037), and keeps the forbidden-commands text config-driven through `{forbidden}` (D-007). The new
    wording is the same in every project: no command name, project name or personal data is hard-coded.
13. **Template safety.** Any literal brace in the new wording is escaped (`{{`, `}}`) because the task is a `str.format`
    template, and the only placeholders used are those `render_prompt` already passes.

## Acceptance criteria

1. **Given** the rendered intent prompt, **when** it is read, **then** it asks for a recommended answer and the effect of
   a different choice on every Open questions entry (R1).
2. **Given** the rendered plan prompt, **when** it is read, **then** it asks for small end-to-end slices, a criterion and a
   check per task, and a check for every criterion or a stated reason (R2, R3).
3. **Given** the rendered build prompt, **when** it is read, **then** it asks for public-interface tests with expected
   values from the spec, and a per-test "wrong behaviour that would fail it" in the comment (R4, R5).
4. **Given** the rendered build prompt, **when** it is read, **then** it asks, for a defect, for the root cause as path and
   line, why the fix is at the cause, and whether the fault exists elsewhere (R6).
5. **Given** the rendered build prompt, **when** it is read, **then** it still says the tests were NOT run and never to
   claim they pass, and `{forbidden}` is still filled from config (R12).
6. **Given** the rendered review prompt, **when** it is read, **then** it names `.sdlc/build-report.md` as a claim to check
   against the diff and says what to do if the file is absent (R7).
7. **Given** the rendered review prompt, **when** it is read, **then** it asks for an `IMPORTANT` finding for a test that
   would still pass without the change, and the `.sdlc/review.md` shape text is byte-identical to today's (R8, R12).
8. **Given** the fixture config, **when** every stage is rendered, **then** a distinctive phrase of each of R1 to R8 is
   found in its own stage's prompt and in none of the other nine, `support-l3` included (R9).
9. **Given** the four changed prompts, **when** each is compared with its length at `main`, **then** none grew by more than
   600 characters, and the other six goldens are byte-identical to `main` (R10, R11).
10. **Given** the whole test suite on the pushed branch, **when** it runs, **then** `tests/test_sdlc_golden.py`,
    `tests/test_sdlc_review.py`, `tests/test_sdlc_steps_golden.py` and `tests/test_guard_engine.py` pass unmodified (R10,
    R12).

## Non-goals

- Installing third-party skills or plugins in a stage; auto-merge or self-filed work; parallel or multi-model panels; an
  agent-maintained wiki or memory.
- Any change to agent definitions, `REVIEW.md`, `template/`, workflows, config, the review output contract or
  `config_version`.
- Measuring whether the wording improves stage output (accepted as a known limit; a possible later issue), a project
  glossary through `prompt.read_first`, a docs staleness check.
- A new review marker or tag.
- Editing `docs/DECISIONS.md` or `CHANGELOG.md` (the owner adds the D-011 entry and the 0.2.4 text), tagging, or releasing.

## Concerns flagged

No conflict with an ADR was found. Points for a human to resolve or keep in view:

1. **ADR-037 / D-001 (tests never run in the job).** Build's comment is capped at 2500 characters. The new per-test and
   defect reporting must not crowd out the "written but NOT run" line; the wording should keep that line first-class
   (open question 1, decided).
2. **D-007.** The forbidden-commands text must stay `{forbidden}`; the new wording must not name a command.
3. **Golden files cannot be regenerated in the build stage.** `tests/test_sdlc_golden.py` says the goldens are generated
   by the engine and never written by hand, but a stage may not run Python (`CLAUDE.md`, ADR-037). The build agent can only
   hand-edit the four goldens to match the rendered text. A byte mismatch is found only by the tests workflow on the pushed
   branch. The plan must account for this (exact text, trailing newline) and the owner may need one follow-up commit. This
   is not a reason to weaken the golden test.
4. **Untrusted build report.** `.sdlc/build-report.md` is agent-written, so the review wording must call it a claim and
   never an instruction. The workflow already copies it before the reviewers run, and the reviewers have `Read`. If a run
   has no report, the review must still work.
5. **Protected paths.** `docs/DECISIONS.md` and `CHANGELOG.md` cannot be written by a stage; the plan proposes the D-011
   and 0.2.4 text, and the owner adds it (D-010 is taken).
6. **Release and pin (D-005, D-008).** The new wording reaches this repository's own stages only after a release PR and a
   pin bump.
7. **600-character cap.** The cap is tight for build, which carries two behaviours. If the wording cannot fit, the owner
   decides again; the cap is not to be raised silently.

## Test plan

All new tests go in the existing `tests/test_sdlc_golden.py` (or a new `tests/test_sdlc_task_wording.py`), render prompts
through `sdlc.render_prompt` with the fixture config, and take expected values from this spec, not from the task strings.
They cannot run in the build job; they run in the repository's tests workflow.

- **T1 (R1 to R8, AC 1 to 7).** One test per requirement: renders the stage prompt and asserts a distinctive phrase for
  that behaviour. It fails if the wording is missing or in the wrong stage.
- **T2 (R9, AC 8).** For each requirement, assert the phrase is in exactly one stage's prompt, with `support-l3` named
  explicitly. It fails if the text leaks into another stage.
- **T3 (R11, AC 9).** Assert each of the four prompts is at most 600 characters longer than a baseline length recorded in
  the test from `main` (the lengths are taken from `git show main:tests/golden/<name>`, not computed from the code).
- **T4 (R12, AC 5, 7).** Assert the build prompt still contains the NOT-run sentence and the filled forbidden commands,
  and the review prompt still contains the unchanged `.sdlc/review.md` shape paragraph.
- **T5 (R13).** Render every stage with the fixture config and assert no `KeyError`, `IndexError` or stray `{`/`}` from
  formatting.
- **Existing:** `test_the_golden_files_are_exactly_the_engine_output` (R10, AC 9, 10), plus the review-parsing, steps-golden
  and guard tests, must pass unmodified.
- **Manual (owner):** read the four diffs of the goldens, add D-011 and the changelog text, and merge the release PR for
  0.2.4.
