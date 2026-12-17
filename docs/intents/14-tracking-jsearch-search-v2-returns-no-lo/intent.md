# Intent: tracking issue #14, JSearch /search-v2 returns no location

## Problem

The owner runs a scheduled job scan in a consuming project (a separate repository). A read-only review of the scans of
15 and 16 December found that every JSearch `/search-v2` job entry (23 of 23) has an empty location, including queries
with no country filter. Country filtering therefore cannot work for that source. Two causes are possible and not yet
told apart: the adapter reads field names the v2 payload does not carry, or the endpoint returns no location at all.
The query record cannot distinguish them. Nothing in the issue was verified against code or a real response sample.

The adapter, the query record and their tests all live in the consuming project. This repository holds no JSearch,
query-record or location concept.

## Proposed outcome

From the owner's side, done means: one code-only pull request in the consuming project, either an adapter fix built on a
real response sample, or a diagnostic that records only field names and whether each is empty, never values. After the
next scheduled scan the owner chooses the follow-up (fix the adapter, or route country queries another way).

From the engine's side, done means: no change in this repository. This issue only tracks the work. The owner either
closes it as not for the engine or moves it to the consuming project's tracker.

## Affected users and systems

- The owner, who reads the scan results.
- The consuming project's JSearch adapter and query record (outside this repository).
- Not affected: `src/sdlc_engine`, the workflows, `template/`, `.github/sdlc-config.json`, other consumers.

## Constraints (cite ADRs and rules it touches)

- No ADR conflict found (D-001 to D-008). Nothing here needs a new D-entry; the ADR the issue mentions belongs to the
  consuming project's own log.
- CLAUDE.md: no project name or personal data in this repository (`tests/test_guard_engine.py`), so docs here refer to
  "the consuming project". Protected paths are changed by a person only.
- The issue's branch and pull request instructions apply to the other repository, not to this checkout.
- Out of scope: the adapter fix, the diagnostic, routing country queries through `/search`, and any change under
  `src/sdlc_engine`, the workflows, `template/` or config.
- If the issue is relabelled, the label must not start a build stage, because there is nothing to build here.

## Open questions

1. Close #14 here, or transfer it to the consuming project's repository?
2. Should the engine's tracker hold consumer bugs in future? If yes, that needs its own decision.
3. Is there a real `/search-v2` response sample in the consuming project? It decides between the adapter fix and the
   diagnostic. This is for that project's work, not for the engine.
