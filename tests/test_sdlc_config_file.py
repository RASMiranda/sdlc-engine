"""ADR-060: the sdlc engine's project values live in .github/sdlc-config.json.

These tests keep the file equal to the built-in values (a typo fails), show that no --config means the built-in values, that a
missing or malformed file stops the run instead of falling back, and that every trusted checkout fetches the file. They parse the
workflow file; no network, no git.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

import sdlc_engine as sdlc
from sdlc_engine import budget, config
from sdlc_engine.config import ConfigError
from engine_paths import ENGINE, FIXTURE, STAGE_WORKFLOW

CONFIG = FIXTURE / ".github" / "sdlc-config.json"                # the fixture project's config
WORKFLOW = STAGE_WORKFLOW                                        # S2: the stage job lives here (the engine's own file)
TESTS_WORKFLOW = FIXTURE / ".github" / "workflows" / "tests.yml"  # the project's tests workflow
PROJECT_CONFIG = '--config "$SDLC_CONFIG"'      # every engine call, decide and budget included (D-004)
LOAD = "Trusted engine code"
ENGINE_NAMES = ("AGENT_BRANCH_PREFIX", "TRUSTED", "WORK", "LABEL_TO_STAGE", "REQUESTABLE_LABELS", "STAGES", "PROTECTED",
                "MAX_FILES", "MAX_ADDED_BYTES", "_CREDENTIAL", "SECRET_PATTERNS_EXTRA", "PROMPT", "FORBIDDEN_COMMANDS")
BUDGET_NAMES = ("MIN_RUN_SECONDS", "DEFAULT_CAP_24H", "DEFAULT_CAP_7D", "MENTION")
PROJECT_PATTERN = r"example-api-key\s*[:=]\s*\w{16,}"        # the fixture project's own credential shape (ADR-065)
# The regex the engine used before the file existed, written out in full: the built-in list plus the project's own key shape (the fixture's).
PINNED_CREDENTIAL = (r"sk-ant-[\w-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{12,}|"
                     r"-----BEGIN [A-Z ]*PRIVATE KEY-----|example-api-key\s*[:=]\s*\w{16,}")
EVENT = {"action": "opened", "issue": {"number": 7, "title": "Add a thing", "state": "open", "labels": [],
                                       "author_association": "OWNER", "user": {"login": "o"}}}


@pytest.fixture
def cfg():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


@pytest.fixture
def engine(monkeypatch):
    """The engine's values, restored after the test: a test that applies another file leaves no trace."""
    for name in ENGINE_NAMES:
        monkeypatch.setattr(sdlc, name, getattr(sdlc, name))
    for name in BUDGET_NAMES:
        monkeypatch.setattr(budget, name, getattr(budget, name))
    return sdlc


def write(tmp_path, data, name="sdlc-config.json"):
    path = tmp_path / name
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def decide_with(folder, *args):
    """The decision the CLI writes for the fixture issue, run with the given options before the command name."""
    folder.mkdir(parents=True, exist_ok=True)
    event, out = folder / "event.json", folder / "decision.json"
    event.write_text(json.dumps(EVENT), encoding="utf-8")
    sdlc.main([*args, "decide", "--event", str(event), "--out", str(out)])
    return json.loads(out.read_text(encoding="utf-8"))


def run_steps():
    """Every `run:` script of the stage job, in order, with its step name."""
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["stage"]["steps"]
    return [(s.get("name", ""), s["run"]) for s in steps if "run" in s]


# ------------------------------------------------------- (a) the file holds the built-in values
def test_the_file_holds_the_built_in_engine_values_and_the_project_text_the_built_ins_leave_out(cfg):
    """The file holds the values the engine's constants also hold, so a typo fails here (ADR-060). The project text,
    the owner's handle and the project's credential shape (ADR-065) are supplied only by the file: the built-ins are
    generic, so the config must carry them."""
    assert cfg["agent_branch_prefix"] == sdlc.AGENT_BRANCH_PREFIX
    assert cfg["artifact_dir"] == sdlc.WORK
    assert set(cfg["trusted_associations"]) == sdlc.TRUSTED and len(cfg["trusted_associations"]) == 3
    assert cfg["label_to_stage"] == sdlc.LABEL_TO_STAGE
    assert set(cfg["requestable_labels"]) == sdlc.REQUESTABLE_LABELS and len(cfg["requestable_labels"]) == len(
        sdlc.REQUESTABLE_LABELS)
    assert cfg["stages"] == sdlc.STAGES
    assert cfg["protected_paths"] == sdlc.PROTECTED
    assert cfg["limits"] == {"max_files": sdlc.MAX_FILES, "max_added_bytes": sdlc.MAX_ADDED_BYTES}
    assert cfg["budget"] == {"cap_24h": budget.DEFAULT_CAP_24H, "cap_7d": budget.DEFAULT_CAP_7D,
                             "min_run_seconds": budget.MIN_RUN_SECONDS, "mention": "@example-owner"}
    assert cfg["secret_patterns_extra"] == [PROJECT_PATTERN]           # supplied by the file ...
    assert sdlc.SECRET_PATTERNS_EXTRA == [] and budget.MENTION == ""     # ... the built-ins are generic
    assert cfg["prompt"] == {
        "never_touch": "`secrets.env` or any `.pem` file",
        "read_first": ["CLAUDE.md", "docs/SDLC.md", "docs/ARCH.md"],
        "support_sources": "README.md and docs/",
        "support_bundle": "`example-tool bundle` output is safe"}
    assert sdlc.PROMPT == sdlc.PROMPT_DEFAULTS                          # the built-in prompt text is the generic one
    assert cfg["test"]["forbidden_commands"] == sdlc.FORBIDDEN_COMMANDS_DEFAULT        # D-007
    assert sdlc.FORBIDDEN_COMMANDS == sdlc.FORBIDDEN_COMMANDS_DEFAULT


def test_the_credential_regex_the_file_builds_is_the_pinned_one(cfg, engine):
    assert "|".join([sdlc._CREDENTIAL_BASE, *cfg["secret_patterns_extra"]]) == PINNED_CREDENTIAL
    engine.configure(config.load(CONFIG))
    assert sdlc._CREDENTIAL.pattern == PINNED_CREDENTIAL


def test_without_a_config_the_credential_regex_is_the_generic_base(engine):
    assert sdlc._CREDENTIAL.pattern == sdlc._CREDENTIAL_BASE


def test_every_stage_output_under_the_artifact_dir_starts_with_it(cfg):
    for name, stage in cfg["stages"].items():
        for path in stage["writes"]:
            if "{n}" in path:
                assert path.startswith(cfg["artifact_dir"] + "/"), (name, path)


def test_the_values_the_yaml_holds_match_the_file(cfg):
    """YAML cannot read JSON, so these values stay in the workflow text. A typo in the file, or a drift, fails here."""
    sdlc_yml, tests_yml = WORKFLOW.read_text(), TESTS_WORKFLOW.read_text()
    branch = cfg["default_branch"]
    assert f"origin/{branch}...HEAD" in sdlc_yml and f"--base {branch} " in sdlc_yml
    assert f"--model {cfg['model']}" in sdlc_yml
    assert f"runs-on: {cfg['runner']}" in sdlc_yml and f"runs-on: {cfg['runner']}" in tests_yml
    assert f'-m "{cfg["commit_title"]}"' in sdlc_yml and f'--title "{cfg["pr_title"]}"' in sdlc_yml
    identity = cfg["git_identity"]
    assert f'user.name "{identity["name"]}"' in sdlc_yml and f'user.email "{identity["email"]}"' in sdlc_yml
    test = cfg["test"]
    assert f'python-version: "{test["python"]}"' in tests_yml
    assert f"- run: {test['command']}" in tests_yml
    assert re.search(rf"^  {re.escape(test['check_name'])}:$", tests_yml, re.M)
    assert (FIXTURE / ".github" / "workflows" / test["workflow"]).is_file()


# ------------------------------------------------------- (b) no --config gives the built-in values; a missing path fails
def test_no_config_argument_loads_as_none_and_the_built_in_values_stay(engine, tmp_path):
    before = {name: getattr(engine, name) for name in ENGINE_NAMES}
    assert config.load(None) is None
    engine.configure(config.load(None))
    assert {name: getattr(engine, name) for name in ENGINE_NAMES} == before


def test_a_config_path_naming_no_file_raises_and_never_falls_back(tmp_path):
    with pytest.raises(ConfigError):
        config.load(tmp_path / "missing.json")


def test_a_missing_config_file_exits_non_zero_and_writes_no_output(tmp_path):
    out = tmp_path / "decision.json"
    event = tmp_path / "event.json"
    event.write_text(json.dumps(EVENT), encoding="utf-8")
    run = subprocess.run([sys.executable, "-m", "sdlc_engine", "--config", str(tmp_path / "missing.json"), "decide",
                          "--event", str(event), "--out", str(out)],
                         cwd=ENGINE, env={**os.environ, "PYTHONPATH": str(ENGINE / "src")}, capture_output=True, text=True)
    assert run.returncode != 0
    assert "config file is missing" in run.stderr
    assert not out.exists()


def test_the_cli_with_no_config_argument_decides_with_the_built_in_values(engine, tmp_path):
    bare = decide_with(tmp_path / "bare")
    assert bare["stage"] == "intent" and bare["branch"] == "agent/7-add-a-thing"


def test_no_config_argument_keeps_the_built_in_budget_caps(engine):
    budget.configure(config.load(None))
    assert (budget.MIN_RUN_SECONDS, budget.DEFAULT_CAP_24H, budget.DEFAULT_CAP_7D) == (30, 60, 240)


# ------------------------------------------------------- (c) a malformed file raises and never falls back
@pytest.mark.parametrize("text", ["{not json", "[]", '"a string"', "null", ""])
def test_a_file_that_is_not_a_json_object_raises(tmp_path, text):
    with pytest.raises(ConfigError):
        config.load(write(tmp_path, text))


MALFORMED = {
    "a required key is missing": lambda d: d.pop("protected_paths"),
    "a key is misspelled": lambda d: d.__setitem__("protectd_paths", d.pop("protected_paths")),
    "turns is text": lambda d: d["stages"]["intent"].__setitem__("turns", "12"),
    "a stage lacks tools": lambda d: d["stages"]["spec"].pop("tools"),
    "a stage has an unknown key": lambda d: d["stages"]["spec"].__setitem__("skippable", True),
    "a stage is not an object": lambda d: d["stages"].__setitem__("intent", ["x"]),
    "stages is empty": lambda d: d.__setitem__("stages", {}),
    "a label maps to no stage": lambda d: d["label_to_stage"].__setitem__("agent:intent", "nope"),
    "a limit is negative": lambda d: d.__setitem__("limits", {"max_files": -1, "max_added_bytes": 400000}),
    "a limit is a boolean": lambda d: d.__setitem__("limits", {"max_files": True, "max_added_bytes": 400000}),
    "artifact_dir uses an unknown placeholder": lambda d: d.__setitem__("artifact_dir", "docs/{x}"),
    "a secret pattern does not compile": lambda d: d.__setitem__("secret_patterns_extra", ["(unclosed"]),
    "trusted_associations is text": lambda d: d.__setitem__("trusted_associations", "OWNER"),
    "prompt is a list": lambda d: d.__setitem__("prompt", ["x"]),
    "prompt has an unknown key": lambda d: d.__setitem__("prompt", {"never": "x"}),
    "prompt.never_touch is a list": lambda d: d.__setitem__("prompt", {"never_touch": ["x"]}),
    "prompt.read_first is empty": lambda d: d.__setitem__("prompt", {"read_first": []}),
    "prompt.read_first is text": lambda d: d.__setitem__("prompt", {"read_first": "CLAUDE.md"}),
    "prompt.support_sources is empty": lambda d: d.__setitem__("prompt", {"support_sources": ""}),
    "budget.mention is a number": lambda d: d["budget"].__setitem__("mention", 5),
    "the branch prefix is empty": lambda d: d.__setitem__("agent_branch_prefix", ""),
    "a budget section has an unknown key": lambda d: d["budget"].__setitem__("cap_1d", 5),
    "a test value is empty": lambda d: d["test"].__setitem__("command", ""),
    "v2 lacks forbidden_commands": lambda d: d["test"].pop("forbidden_commands"),
    "v1 has forbidden_commands": lambda d: d.__setitem__("config_version", 1),
    "forbidden_commands is empty": lambda d: d["test"].__setitem__("forbidden_commands", []),
    "forbidden_commands is text": lambda d: d["test"].__setitem__("forbidden_commands", "python"),
    "forbidden_commands has an empty entry": lambda d: d["test"].__setitem__("forbidden_commands", ["python", ""]),
    "forbidden_commands has a non-string entry": lambda d: d["test"].__setitem__("forbidden_commands", ["python", 3]),
    "a forbidden command has a backtick": lambda d: d["test"].__setitem__("forbidden_commands", ["py`thon"]),
    "a forbidden command has a newline": lambda d: d["test"].__setitem__("forbidden_commands", ["python\nrm"]),
    "a forbidden command has a leading space": lambda d: d["test"].__setitem__("forbidden_commands", [" python"]),
    "a forbidden command has a trailing space": lambda d: d["test"].__setitem__("forbidden_commands", ["python "]),
    "config_version is 3": lambda d: d.__setitem__("config_version", 3),
    "config_version is 0": lambda d: d.__setitem__("config_version", 0),
    "config_version is the text 2": lambda d: d.__setitem__("config_version", "2"),
    "config_version is true": lambda d: d.__setitem__("config_version", True),
}


@pytest.mark.parametrize("change", MALFORMED.values(), ids=MALFORMED.keys())
def test_a_file_with_a_bad_value_raises(cfg, tmp_path, change):
    change(cfg)
    with pytest.raises(ConfigError):
        config.load(write(tmp_path, cfg))


def test_the_engine_stops_on_a_malformed_file_and_writes_no_decision(engine, tmp_path, cfg):
    cfg["limits"]["max_files"] = "60"
    bad = write(tmp_path, cfg)
    with pytest.raises(ConfigError):
        decide_with(tmp_path / "run", "--config", str(bad))
    assert not (tmp_path / "run" / "decision.json").exists()
    with pytest.raises(ConfigError):
        budget.main(["--config", str(bad), "--run-id", "1"])        # raised before any call to gh


def test_the_engine_uses_the_values_in_the_file_it_is_given(engine, tmp_path, cfg):
    cfg["agent_branch_prefix"] = "bot/"
    decision = decide_with(tmp_path / "run", "--config", str(write(tmp_path, cfg)))
    assert decision["branch"] == "bot/7-add-a-thing"
    assert engine.AGENT_BRANCH_PREFIX == "bot/"


# ------------------------------------------------------- (d) every trusted load fetches the file, and every call reads it from there
def config_checkouts():
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["stage"]["steps"]
    return [s for s in steps if s.get("name", "").startswith(LOAD) and "uses" in s and s["with"].get("path") == "project-config"]


def test_every_trusted_load_checks_out_the_config_file_from_the_trigger_commit():
    checkouts = config_checkouts()
    assert len(checkouts) == 4              # before decide, before the agent, after the stage agents, after the reviewers
    for s in checkouts:
        assert s["with"]["repository"] == "${{ github.repository }}" and s["with"]["ref"] == "${{ github.sha }}", s["name"]
        entries = [line.strip() for line in s["with"]["sparse-checkout"].splitlines() if line.strip()]
        assert entries == [".github/sdlc-config.json"], s["name"]
        assert s["with"]["sparse-checkout-cone-mode"] is False and s["with"]["persist-credentials"] is False, s["name"]


def test_every_engine_call_passes_the_config_it_reads():
    """D-004: decide and budget no longer read the workspace; every call, first to last, reads the one config path the
    use-it step exports, with the engine's code from the engine checkout."""
    calls = [(name, line) for name, script in run_steps() for line in script.splitlines() if "-m sdlc_engine" in line]
    assert calls
    for name, line in calls:
        assert PROJECT_CONFIG in line and 'PYTHONPATH="$TRUSTED_SRC" python -P -m sdlc_engine' in line, (name, line)
        assert "PYTHONPATH=src" not in line and ".github/sdlc-config.json" not in line, (name, line)


def test_the_file_the_first_steps_read_is_in_the_repository_root_config_dir():
    assert CONFIG.is_file() and config.load(CONFIG) is not None


# ------------------------------------------------------- (d) D-007: config_version 2 and test.forbidden_commands
def build_prompt(engine, cfg_data, tmp_path):
    """The build prompt after the engine applies ``cfg_data`` (written to a file and loaded, so validation runs too)."""
    engine.configure(config.load(write(tmp_path, cfg_data)))
    event = {"action": "labeled", "label": {"name": "agent:build"}, "sender": {"type": "User", "login": "owner"},
             "issue": {"number": 7, "title": "Add a thing", "state": "open", "labels": [], "author_association": "OWNER",
                       "user": {"login": "owner"}}}
    decision = sdlc.decide(event, [])
    assert decision["run"] and decision["stage"] == "build"
    return sdlc.render_prompt(decision)


def test_a_version_1_file_without_forbidden_commands_still_loads_and_renders_the_pinned_build_prompt(engine, cfg, tmp_path):
    cfg["config_version"] = 1
    cfg["test"].pop("forbidden_commands")
    text = build_prompt(engine, cfg, tmp_path)
    assert text.encode("utf-8") == (ENGINE / "tests" / "golden" / "prompt-build.md").read_bytes()
    assert sdlc.FORBIDDEN_COMMANDS == sdlc.FORBIDDEN_COMMANDS_DEFAULT


@pytest.mark.parametrize("commands,wording", [(["mvn", "npm"], "`mvn` or `npm`"), (["mvn"], "`mvn`"),
                                              (["mvn", "npm", "gradle"], "`mvn`, `npm` or `gradle`"),
                                              (["a", "b", "c", "d"], "`a`, `b`, `c` or `d`")])
def test_the_build_prompt_names_the_commands_the_config_lists(engine, cfg, tmp_path, commands, wording):
    cfg["test"]["forbidden_commands"] = commands
    text = build_prompt(engine, cfg, tmp_path)
    assert f"Do not run {wording}. Your comment must say" in text
    assert "`pytest` or `pip`" not in text and "Do not run `python`" not in text
    assert sdlc.FORBIDDEN_COMMANDS == commands


def test_the_defaults_are_python_pytest_and_pip_and_configure_copies_the_list(engine, cfg, tmp_path):
    assert sdlc.FORBIDDEN_COMMANDS_DEFAULT == ["python", "pytest", "pip"] and sdlc.FORBIDDEN_COMMANDS == ["python", "pytest", "pip"]
    assert sdlc.FORBIDDEN_COMMANDS is not sdlc.FORBIDDEN_COMMANDS_DEFAULT
    build_prompt(engine, cfg, tmp_path)
    assert sdlc.FORBIDDEN_COMMANDS is not cfg["test"]["forbidden_commands"]
