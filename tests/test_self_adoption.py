"""D-008: this repository consumes its own last release, pinned by full SHA, and never the tree being changed."""
import fnmatch
import json
import re

import yaml

from engine_paths import ENGINE
from sdlc_engine import project_check
from test_guard_engine import ENGINE_REPO

CALLER = ENGINE / ".github" / "workflows" / "sdlc.yml"
TESTS = ENGINE / ".github" / "workflows" / "tests.yml"
CONFIG = ENGINE / ".github" / "sdlc-config.json"
USES = re.compile(r"^\s*uses:\s*(\S+)@([0-9a-f]{40})\s+#\s*v\d+\.\d+\.\d+\s*$", re.M)


def config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def protected(path):
    return any(fnmatch.fnmatch(path, p.replace("**", "*")) or path.startswith(p.rstrip("*")) for p in config()["protected_paths"])


def test_the_project_check_passes_on_this_repository():
    assert project_check.check_project(ENGINE) == []


def test_the_caller_pins_the_stage_workflow_by_full_sha_with_a_version_comment():
    text = CALLER.read_text(encoding="utf-8")
    found = USES.findall(text)
    assert len(found) == 1 and found[0][0] == f"{ENGINE_REPO}/.github/workflows/sdlc-stage.yml", found
    for use in re.findall(r"^\s*uses:\s*(\S+)", text, re.M):
        assert not use.startswith("./") and "@" in use, use
        assert not re.search(r"@(main|master|v\d[\w.]*)$", use), use
    assert "uses: ./" not in text


def test_only_the_owner_starts_a_stage():
    assert config()["trusted_associations"] == ["OWNER"]
    text = CALLER.read_text(encoding="utf-8")
    assert text.count('fromJSON(\'["OWNER"]\')') == 2          # the job `if` and the concurrency group
    assert "COLLABORATOR" not in text and "MEMBER" not in text


def test_the_tests_workflow_can_be_dispatched_and_uses_no_secret():
    text = TESTS.read_text(encoding="utf-8")
    doc = yaml.safe_load(text)
    assert "workflow_dispatch" in doc[True]                       # PyYAML reads the key `on` as True
    assert "secrets." not in text
    assert doc["permissions"] == {"contents": "read"} and "pytest" in doc["jobs"]


def test_the_paths_that_must_not_change_by_agent_are_protected_and_the_engine_source_is_not():
    for path in (".github/sdlc-config.json", ".github/workflows/sdlc.yml", ".claude/settings.json", "CHANGELOG.md",
                 "pyproject.toml", "tests/test_guard_engine.py", "docs/DECISIONS.md", "template/REVIEW.md",
                 "src/sdlc_engine/release.py", "src/sdlc_engine/project_check.py"):
        assert protected(path), path
    for path in ("src/sdlc_engine/__init__.py", "src/sdlc_engine/budget.py", "tests/test_sdlc.py"):
        assert not protected(path), path
    assert config()["budget"]["mention"] == "" and (config()["budget"]["cap_24h"], config()["budget"]["cap_7d"]) == (20, 60)
