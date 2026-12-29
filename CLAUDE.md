# CLAUDE.md

Rules for every agent and person working in this repository (the engine). Read `docs/SECURITY-MODEL.md` and
`docs/DECISIONS.md` first.

- Standard library only in `src/sdlc_engine/`. The tests may use pytest and PyYAML.
- No project name, personal data or secret anywhere; `tests/test_guard_engine.py` enforces it.
- Stages never execute repository code: no `python`, `pytest`, `pip` or `python -m` of anything in this tree.
- Every `uses:` is a full 40-hex commit SHA with the version in a comment. This repository calls its own last release,
  never `./`, a branch or a tag (D-008).
- A release happens only by merging a release PR (D-005). Never create, move or push a `v*` tag.
- Protected paths (`protected_paths` in `.github/sdlc-config.json`) are never written by an `sdlc` workflow stage. An
  interactive agent session may change one only when the owner asks for that change in the session, through a pull
  request that a person merges (D-010).
