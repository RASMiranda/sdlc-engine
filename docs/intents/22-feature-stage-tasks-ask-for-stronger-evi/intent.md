# Intent: Stage tasks ask for stronger evidence (#22)

## Problem

The engine's built-in stage tasks (`_TASKS` in `src/sdlc_engine/__init__.py`) ask for artefacts but not for the evidence
behind them. An intent can leave an open question with no recommended answer. A plan can list tasks that no acceptance
criterion or check ties to. Tests are written but never run in the job (ADR-037), so nothing says what each one would
catch. A bug fix can land at the symptom. The reviewer has no instruction to check the build's own report against the
diff, or to flag a test that would pass without the change. The owner wants the prompts to ask for that evidence, using
practices from public agent-skill collections, with wording changes only.

From the owner's side, "done" is:
- Each of five behaviours is in its own stage's task text and in no other.
- The four goldens (intent, plan, build, review) match the rendered prompts byte for byte; the other goldens do not change.
- Each of the four prompts grows by at most 600 characters.
- The shape of `.sdlc/review.md`, config keys, workflows, permissions, tools, turn caps, models and `config_version` do not change.

## Proposed outcome

1. **intent:** each Open question carries a recommended answer and what changes if the owner chooses otherwise.
2. **plan:** Tasks are ordered as small end-to-end slices. Each task names the acceptance criterion it serves and the check
   that proves it. Every criterion maps to at least one check, or the plan says why not.
3. **build, tests:** each new test drives a public interface and takes its expected value from the spec, not from the code
   under test. The report says, for each new test, which wrong behaviour would make it fail.
4. **build, defects:** the report names the root cause as path and line, says why the fix is at the cause and not at the
   symptom, and says whether the same fault exists elsewhere.
5. **review:** the reviewer treats the build's report as a claim to check against the diff, not as evidence, and reports a
   new or changed test that would still pass without the change as a finding.

The effect reaches stage runs only after a release and a pin bump.

## Affected users and systems

- The repository owner and code owner, who read the intents, plans, build reports and reviews these prompts produce.
- Every consumer project of the engine, after it bumps its pin; the prompt text is shared.
- `_TASKS` for `intent`, `plan`, `build` and `review` in `src/sdlc_engine/__init__.py`, and the goldens
  `tests/golden/prompt-intent.md`, `prompt-plan.md`, `prompt-build.md`, `prompt-review.md`.
- Not affected: `support-l3` (it only says "same sections as the intent stage", so it shares no text with `intent`),
  `spec`, `release` and the support stages.

## Constraints (cite ADRs and rules it touches)

- ADR-037 (D-001 extraction, SECURITY-MODEL): the build agent cannot run tests. The build comment must still say plainly
  that tests were written but NOT run, and never claim they pass. The comment cap of 2500 characters stays, so the new
  reporting must not crowd that line out.
- D-007: the forbidden-commands text stays config-driven (`{forbidden}`); no command name is hard-coded.
- Review output contract: line 1 and the `IMPORTANT`/`NIT`/`PRE-EXISTING` line shape are parsed by code and do not change.
  The `Checks:` line stays workflow-written.
- D-004 and `config_version`: no config key, workflow, permission, tool list, turn cap or model changes; not breaking.
- D-005 and D-001 (d): a release happens only by merging a release PR. Nothing tags by hand.
- D-008: the engine's own stages run the pinned release, so this change affects them only after a release and a pin bump.
- `CLAUDE.md`: standard library only; no project name, personal data or secret (`tests/test_guard_engine.py`); stages never
  execute repository code.
- Protected paths: `docs/DECISIONS.md`, `CHANGELOG.md`, `.claude/**`, `REVIEW.md`, `template/**` and the workflows are not
  written by a stage. The owner adds the decision and changelog text. The next ADR number is D-011 (D-010 is taken).
- Out of scope, as the issue states: installing third-party skills or plugins; auto-merge or self-filed work; parallel or
  multi-model panels; an agent-maintained wiki or memory; changes to agent definitions, `REVIEW.md`, `template/`,
  workflows or config. Later candidates, not here: a way to measure prompt quality, a project glossary via
  `prompt.read_first`, a docs staleness check.
- Finding from the repo: `.github/workflows/sdlc-stage.yml` already copies the build comment to `.sdlc/build-report.md`
  for the review job (and removes it after), so item 5 needs task wording only, no workflow change. Whether the review
  agent's read permissions cover `.sdlc/` is not yet checked; the spec should check it.

## Open questions

1. **Build carries two behaviours (tests and defects) in a 600-character growth cap.**
   Recommended: keep the cap and tighten the wording; the NOT-run line stays first-class.
   If the owner chooses otherwise: raising the cap for build only changes the issue's "no more than 600" criterion.
2. **How does the reviewer report a test that would pass without the change?**
   Recommended: as an existing `IMPORTANT` line, with no new marker.
   Otherwise: a new tag changes the parsed `review.md` contract, which the issue rules out.
3. **Does the defect wording apply to defects only?**
   Recommended: yes; features keep the current wording.
   Otherwise: every build report gets longer and the 600-character budget is under more pressure.
4. **May the review task name `.sdlc/build-report.md`?**
   Recommended: yes; it is a wording change and the file is already provided.
   Otherwise: item 5 has no "claim" to check, and should be dropped.
5. **Accept that nothing measures whether the new wording improves output?**
   Recommended: yes, as a known limit; the tests prove only that the text is present.
   Otherwise: a fixed set of sample issues compared before and after becomes a separate issue.
6. **Release this as a non-breaking 0.2.4 by release PR, with the owner adding a D-011 entry and the changelog text?**
   Recommended: yes.
   Otherwise: with no release, the pinned engine never runs the new wording.
