# Spec: tracking issue #14, JSearch /search-v2 returns no location

Source: `intent.md` in this folder. The defect is in the consuming project (a separate repository). The intent
concludes that this repository needs no change. This spec therefore defines a tracking outcome, not engine code.

## Requirements

1. This repository's engine code and config stay unchanged for #14: nothing under `src/sdlc_engine/`, `.github/`,
   `template/`, `.github/sdlc-config.json` or the workflows is modified.
2. No JSearch, query-record, job or location concept is added to this repository (code, tests, docs or config).
3. Docs written for #14 refer to "the consuming project". They contain no project name, personal data, job data or
   secret (`tests/test_guard_engine.py` stays green).
4. The only files this work adds under `docs/intents/14-.../` are `intent.md` and `spec.md`.
5. The issue is closed here or moved to the consuming project's tracker by a person, not by an agent.
6. No stage that builds (`agent:plan`, build or later) is started for #14 unless a person first records an engine-side
   change that needs building.
7. The consuming project's follow-up (outside this repository) is described only as a pointer for the owner:
   - If a real `/search-v2` sample exists there, fix the adapter and add a test on that sample.
   - Otherwise add a diagnostic recording field names and empty/non-empty booleans only, never values.
   - After the next scan, choose between an adapter fix and routing country queries through `/search`.

## Acceptance criteria

1. Given the #14 branch, When its diff against `main` is listed, Then it holds only files under
   `docs/intents/14-tracking-jsearch-search-v2-returns-no-lo/`.
2. Given the full test suite, When it runs (pytest, including `tests/test_guard_engine.py`), Then it passes with no
   test edited or skipped.
3. Given `grep -ri` for "jsearch", "search-v2" and "location" over `src/`, `template/` and `.github/`, When run, Then
   nothing about this issue is found (existing unrelated matches, if any, are unchanged).
4. Given the intent PR is reviewed, When the owner decides, Then #14 is closed here or transferred, and no `agent:plan`
   label is applied.
5. Given someone applies `agent:plan` anyway, When the plan stage starts, Then the plan states that there is nothing to
   build and proposes no change (see concern 2).

## Non-goals

- The adapter fix, the `location_fields` diagnostic, routing country queries through `/search`, and the decision entry
  the issue mentions. All belong to the consuming project.
- Making the engine a tracker for consumer bugs (open question 2 of the intent; needs its own decision).
- Verifying the issue's claims. No code, sample or API was read, and this stage has no network.
- A new D-entry. No D-001 to D-008 conflict was found.

## Concerns flagged

1. No ADR conflict (D-001 to D-008). The issue's own ADR reference (the search-v2 decision, ADR-106) is in the consuming
   project's log, not this one. It is not ours to read or cite.
2. Label risk. The issue carries `agent:spec` and the next gate is `agent:plan`. Plan and build have nothing to do here.
   A human should not apply `agent:plan`; close or transfer instead. (Rule: CLAUDE.md protected paths and scope; no
   ADR number applies.)
3. Guardrail on names. The issue text names the consuming project and its files. Copying those into docs here would break
   `tests/test_guard_engine.py`. The intent and this spec use "the consuming project" for that reason.
4. The issue tells the reader to open a PR with the REST API and to branch from `origin/main` in the other repository.
   Those steps are not followed here (no network; wrong repository).
5. Unverified input. All evidence in the issue is second-hand. Treat the two proposed causes as hypotheses.
6. Open for a person: close here or transfer (intent question 1); whether the engine tracks consumer bugs (question 2).

## Test plan

No new tests; there is no engine behaviour to test.

- Run the existing suite unchanged: `tests/test_guard_engine.py` (no project name, personal data or secret) must pass
  with the two docs in place. This covers requirements 3 and acceptance criterion 2.
- Review the PR file list by eye for requirements 1, 2 and 4 (acceptance criterion 1).
- If the owner moves the work to the consuming project, its own test plan applies there: a made-up response with one
  empty location-like field, one non-empty one and one invalid name must yield the two valid names as `false` and
  `true`, no values, and omit the invalid name. That test is theirs and is not added here.
