# CLAUDE.md

Rules for every agent and person working in this repository (the engine). Read `docs/SECURITY-MODEL.md` and
`docs/DECISIONS.md` first.

- Standard library only in `src/sdlc_engine/`. The tests may use pytest and PyYAML.
- No project name, personal data or secret anywhere; `tests/test_guard_engine.py` enforces it.
- Stages never execute repository code: no `python`, `pytest`, `pip` or `python -m` of anything in this tree.
- Every `uses:` is a full 40-hex commit SHA with the version in a comment. This repository calls its own last release,
  never `./`, a branch or a tag (D-008).
- A release happens only by merging a release PR (D-005). Never create, move or push a `v*` tag.
- Protected paths (`.github/sdlc-config.json`) are changed by a person, never by an agent.
