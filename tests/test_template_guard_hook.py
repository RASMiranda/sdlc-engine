"""The template's PreToolUse guard (D-009), tested only as a subprocess: the script is never imported.

Two things are under test. The script (``template/scripts/hooks/guard.py``) run as ``python3 -I`` with a payload on stdin,
with ``GITHUB_ACTIONS`` set to ``true`` and unset. And the ``command`` of the template ``settings.json``, run through
``sh -c`` against a copy of the project: only exit 0 may pass, and every other outcome of the script must become exit 2,
because Claude Code blocks a call on exit 2 alone.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from engine_paths import ENGINE

TEMPLATE = ENGINE / "template"
SCRIPT = TEMPLATE / "scripts" / "hooks" / "guard.py"
SETTINGS = TEMPLATE / ".claude" / "settings.json"
WRITE_TOOLS = ["Write", "Edit", "MultiEdit", "NotebookEdit"]


def hook_command():
    return json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]["PreToolUse"][0]["hooks"][0]["command"]


def env_for(root, actions, path=None):
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "CLAUDE_PROJECT_DIR")}
    if root is not None:
        env["CLAUDE_PROJECT_DIR"] = str(root)
    if actions:
        env["GITHUB_ACTIONS"] = "true"
    if path is not None:
        env["PATH"] = path
    return env


def as_bytes(payload):
    return payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")


def run(payload, root, actions, script=SCRIPT):
    return subprocess.run(["python3", "-I", str(script)], input=as_bytes(payload), capture_output=True, timeout=60,
                          env=env_for(root, actions))


def code(payload, root, actions, script=SCRIPT):
    return run(payload, root, actions, script).returncode


def bash(command):
    return {"tool_name": "Bash", "tool_input": {"command": command}}


def write_event(tool, path, cwd=None):
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    event = {"tool_name": tool, "tool_input": {key: path}}
    if cwd is not None:
        event["cwd"] = str(cwd)
    return event


@pytest.fixture
def project(tmp_path):
    """A project with the guarded places, and symlinks into them and out of it."""
    root = tmp_path / "project"
    for rel in ("docs", ".claude", ".git/hooks", "scripts/hooks"):
        (root / rel).mkdir(parents=True)
    (root / "scripts" / "hooks" / "guard.py").write_text("# stand-in\n")
    (tmp_path / "outside").mkdir()
    (root / "docs" / "cfg").symlink_to(root / ".claude", target_is_directory=True)
    (root / "docs" / "guard-link.py").symlink_to(root / "scripts" / "hooks" / "guard.py")
    (root / "docs" / "outside").symlink_to(tmp_path / "outside", target_is_directory=True)
    return root


@pytest.fixture(params=[True, False], ids=["actions", "local"])
def actions(request):
    return request.param


# ------------------------------------------------------------------------------------ 1. unreadable input (R2)
@pytest.mark.parametrize("payload", [b"", b"\xff\xfe\x00", b"not json", b"[]", b"null", b"{}", b'"Bash"',
                                     {"tool_name": 5}, {"tool_name": None}, {"tool_name": ["Bash"]}, {"cwd": "/"}],
                         ids=["empty", "not-utf8", "not-json", "list", "null", "empty-object", "string", "name-int",
                              "name-null", "name-list", "no-name"])
def test_input_the_guard_cannot_read_is_refused_with_one_stderr_line_and_no_stdout(project, actions, payload):
    result = run(payload, project, actions)
    assert result.returncode == 2
    assert result.stdout == b""
    assert len(result.stderr.decode().strip().splitlines()) == 1


@pytest.mark.parametrize("payload", [{"tool_name": "Bash"}, {"tool_name": "Bash", "tool_input": []},
                                     {"tool_name": "Bash", "tool_input": {}},
                                     {"tool_name": "Bash", "tool_input": {"command": 5}},
                                     {"tool_name": "Write"}, {"tool_name": "Edit", "tool_input": "x"}])
def test_a_shell_or_write_call_whose_arguments_cannot_be_read_is_refused(project, actions, payload):
    assert code(payload, project, actions) == 2


def test_the_guard_never_prints_the_payload(project):
    secret = "payload-marker-text"
    result = run(bash("git diff --output=" + secret), project, True)
    assert result.returncode == 2 and secret.encode() not in result.stdout + result.stderr


# ------------------------------------------------------------------------------------------ 2. allowed (R4, R10)
@pytest.mark.parametrize("payload", [
    write_event("Write", "docs/x.md"), bash("git diff HEAD~1"), bash("git log --oneline"), bash("git status"),
    bash("git diff --stat"), bash("ls docs"), {"tool_name": "SomeNewTool", "tool_input": {"x": 1}},
    {"tool_name": "Read", "tool_input": {"file_path": ".claude/settings.json"}},
    {"tool_name": "Grep", "tool_input": {"pattern": "a"}}, {"tool_name": "Glob"},
], ids=["write-docs", "diff", "log", "status", "stat", "ls", "unknown-tool", "read-guarded", "grep", "glob-no-input"])
def test_an_allowed_call_exits_zero_with_no_output(project, actions, payload):
    result = run(payload, project, actions)
    assert result.returncode == 0 and result.stdout == b"" and result.stderr == b""


# -------------------------------------------------------------------------------------- 3. write targets (R6)
REFUSED_TARGETS = [
    ("", "scripts/hooks/guard.py"), ("", ".claude/settings.json"), ("", ".claude/agents/dev.md"), ("", ".git/config"),
    ("", ".git/hooks/pre-commit"), ("", ".CLAUDE/settings.json"), ("", "./scripts/../.git/config"),
    ("", "../x"), ("", "docs/../../x"), ("", "ABS:.claude/settings.json"), ("", "ABS:../x"),
    ("", "docs/cfg/settings.json"), ("", "docs/guard-link.py"), ("", "docs/outside/f.txt"),
    (".claude", "settings.json"), (".git", "config"), ("docs", "../.git/config"), ("scripts/hooks", "guard.py"),
    ("..", "x"),
]


def resolve(root, path):
    return str(root / path[4:]) if path.startswith("ABS:") else path


@pytest.mark.parametrize("tool", WRITE_TOOLS)
@pytest.mark.parametrize("cwd,path", REFUSED_TARGETS)
def test_in_actions_a_write_to_a_guarded_or_outside_target_is_refused(project, tool, cwd, path):
    result = run(write_event(tool, resolve(project, path), project / cwd), project, True)
    assert result.returncode == 2 and result.stdout == b""
    assert len(result.stderr.decode().strip().splitlines()) == 1


@pytest.mark.parametrize("tool", WRITE_TOOLS)
@pytest.mark.parametrize("cwd,path", REFUSED_TARGETS)
def test_outside_actions_the_same_writes_are_not_the_guards_business(project, tool, cwd, path):
    assert code(write_event(tool, resolve(project, path), project / cwd), project, False) == 0


@pytest.mark.parametrize("tool", WRITE_TOOLS)
def test_a_relative_path_without_cwd_resolves_against_the_project_root(project, tool):
    assert code(write_event(tool, ".claude/settings.json"), project, True) == 2
    assert code(write_event(tool, "docs/x.md"), project, True) == 0


@pytest.mark.parametrize("tool", WRITE_TOOLS)
@pytest.mark.parametrize("cwd,path", [("", "docs/x.md"), ("", "scripts/hooks/other.py"), ("", "scripts/x.py"),
                                      ("", ".github/workflows/x.yml"), ("", ".gitignore"), ("", "ABS:docs/x.md"),
                                      ("docs", "y.md"), ("docs", "../README.md"), ("", "new/dir/file.txt")])
def test_in_actions_a_write_elsewhere_in_the_project_is_allowed(project, tool, cwd, path):
    assert code(write_event(tool, resolve(project, path), project / cwd), project, True) == 0


@pytest.mark.parametrize("tool", WRITE_TOOLS)
def test_in_actions_a_write_with_no_usable_path_is_refused(project, tool):
    for args in ({}, {"file_path": ""}, {"file_path": 5}, {"notebook_path": None}):
        assert code({"tool_name": tool, "tool_input": args}, project, True) == 2, args


# --------------------------------------------------------------------------------- 4. Bash write patterns (R7)
BASH_WRITES = [
    "sed -i s/a/b/ .claude/settings.json", "sed --in-place s/a/b/ .claude/settings.json",
    "echo x >> .git/hooks/pre-commit", "echo x > scripts/hooks/guard.py", "echo x | tee .claude/settings.json",
    "cp /tmp/a .claude/settings.json", "mv a scripts/hooks/guard.py", "rm -rf .git/hooks", "ln -s a .claude/b",
    "install a scripts/hooks/guard.py", "truncate -s0 .claude/settings.json", "dd of=.git/config", "touch .git/x",
    "chmod 777 .claude", "git config core.hooksPath x", "git config user.name x", "git -C . config x y",
    "git checkout -- .claude/settings.json", "git restore .claude/settings.json",
    "python3 -c \"open('.claude/settings.json','w')\"", "perl -e 'unlink q(.claude/x)'", "ruby -e 'File.write(%q(.git/x), 1)'",
    "node -e \"require('fs').writeFileSync('scripts/hooks/guard.py','')\"",
    "sh -c 'echo x > .git/config'", "bash -c 'cat .claude/settings.json'", "echo hi; rm .claude/settings.json",
    "cat a | tee scripts/hooks/guard.py",
]


@pytest.mark.parametrize("command", BASH_WRITES)
def test_in_actions_a_shell_write_to_a_guarded_target_is_refused(project, command):
    result = run(bash(command), project, True)
    assert result.returncode == 2 and result.stdout == b""
    assert len(result.stderr.decode().strip().splitlines()) == 1


@pytest.mark.parametrize("command", [c for c in BASH_WRITES if "--output" not in c])
def test_outside_actions_the_same_shell_commands_are_not_the_guards_business(project, command):
    assert code(bash(command), project, False) == 0


@pytest.mark.parametrize("command", ["cat .claude/settings.json", "git diff -- scripts/hooks/guard.py",
                                     "git log -- .claude", "grep -r x .git", "ls -la .claude", "echo hello",
                                     "git diff HEAD~1 -- docs", "git status --short"])
def test_in_actions_reading_a_guarded_target_or_a_plain_command_is_allowed(project, command):
    assert code(bash(command), project, True) == 0


# ----------------------------------------------------------------------------- 5. --output and --no-index (R8, R9)
OUTPUT_FORMS = [
    "git diff --output=out.txt", "git log --output out.txt", "git diff --out=x", "git diff --out x", "git diff --outp=x",
    "git diff --outpu=x", "git log --outpu x", "git log --oneline --output=x", "git diff HEAD -- --output=x",
    "git diff --stat --outp x HEAD", "echo $(git diff --output=x)", "echo `git log --output=x`", "git diff \"--output=x\"",
    "git diff --out\"\"put=x", "git diff --out\\put=x", "git diff --output", "git -C docs diff --output=x",
    "cd docs && git log --output=x", "GIT_PAGER=cat git diff --output=x",
]


@pytest.mark.parametrize("command", OUTPUT_FORMS)
def test_git_output_in_any_form_is_refused_in_actions_and_locally(project, actions, command):
    result = run(bash(command), project, actions)
    assert result.returncode == 2 and result.stdout == b""
    assert len(result.stderr.decode().strip().splitlines()) == 1


@pytest.mark.parametrize("command", ["git diff --no-index a b", "git diff --no-index", "git diff a b --no-index",
                                     "cd docs && git diff --no-index /a /b", "echo $(git diff --no-index a b)",
                                     "git diff --no\"-\"index a b"])
def test_git_diff_no_index_is_refused_in_actions_and_locally(project, actions, command):
    assert code(bash(command), project, actions) == 2


# ---------------------------------------------------------------------------------------- 6. internal failure (R3)
@pytest.mark.parametrize("raised", ["RuntimeError('boom')", "KeyError('k')", "SystemExit(0)", "SystemExit(1)",
                                    "KeyboardInterrupt()", "MemoryError()"])
def test_any_failure_inside_the_script_exits_two(tmp_path, project, actions, raised):
    broken = tmp_path / "copy" / "scripts" / "hooks" / "guard.py"
    broken.parent.mkdir(parents=True)
    text = SCRIPT.read_text(encoding="utf-8")
    marker = "def check(event, root, in_actions):\n"
    assert marker in text
    broken.write_text(text.replace(marker, marker + f"    raise {raised}\n"), encoding="utf-8")
    result = run(write_event("Write", "docs/x.md"), project, actions, broken)
    assert result.returncode == 2 and result.stdout == b""
    assert len(result.stderr.decode().strip().splitlines()) == 1


def test_the_copy_without_the_injected_failure_allows_the_same_call(tmp_path, project, actions):
    copy = tmp_path / "copy" / "scripts" / "hooks" / "guard.py"
    copy.parent.mkdir(parents=True)
    shutil.copy(SCRIPT, copy)
    assert code(write_event("Write", "docs/x.md"), project, actions, copy) == 0


# ------------------------------------------------------------------------------------------- 7. the wrapper (R12, R15)
def make_project(tmp_path, script_text=None):
    proj = tmp_path / "wrapped"
    (proj / "scripts" / "hooks").mkdir(parents=True)
    if script_text is not None:
        (proj / "scripts" / "hooks" / "guard.py").write_text(script_text, encoding="utf-8")
    return proj


def run_command(proj, payload, path=None, actions=True, set_project=True):
    return subprocess.run([shutil.which("sh"), "-c", hook_command()], input=as_bytes(payload), capture_output=True,
                          timeout=60, env=env_for(proj if set_project else None, actions, path))


ALLOWED_CALL = write_event("Write", "docs/x.md")
BROKEN_SCRIPTS = {
    "syntax-error": "def (:\n",
    "raises": "raise RuntimeError('x')\n",
    "exit-one": "import sys\nsys.exit(1)\n",
    "exit-seven": "import sys\nsys.exit(7)\n",
    "killed": "import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n",
    "import-missing": "import a_module_that_does_not_exist\n",
}


def test_the_template_command_runs_python_isolated_on_the_script_and_ends_in_exit_two():
    command = hook_command()
    assert command.startswith("python3 -I ") and "$CLAUDE_PROJECT_DIR/scripts/hooks/guard.py" in command
    assert command.rstrip().endswith("|| exit 2")


def test_the_wrapper_refuses_when_the_script_is_missing(tmp_path):
    result = run_command(make_project(tmp_path), ALLOWED_CALL)
    assert result.returncode == 2


def test_the_wrapper_refuses_when_the_project_dir_is_not_set(tmp_path):
    assert run_command(make_project(tmp_path, SCRIPT.read_text(encoding="utf-8")), ALLOWED_CALL, set_project=False).returncode == 2


@pytest.mark.parametrize("name", sorted(BROKEN_SCRIPTS))
def test_the_wrapper_turns_a_failing_script_into_exit_two(tmp_path, name):
    assert run_command(make_project(tmp_path, BROKEN_SCRIPTS[name]), ALLOWED_CALL).returncode == 2


def test_the_wrapper_refuses_when_python3_is_not_on_the_path(tmp_path):
    proj = make_project(tmp_path, SCRIPT.read_text(encoding="utf-8"))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "sh").symlink_to(shutil.which("sh"))
    assert run_command(proj, ALLOWED_CALL, path=str(bin_dir)).returncode == 2
    assert run_command(proj, ALLOWED_CALL).returncode == 0          # the same project passes with the normal PATH


def test_the_wrapper_passes_a_valid_allowing_script(tmp_path):
    assert run_command(make_project(tmp_path, "import sys\nsys.exit(0)\n"), ALLOWED_CALL).returncode == 0


@pytest.mark.parametrize("actions", [True, False], ids=["actions", "local"])
def test_the_wrapper_with_the_real_script_allows_and_refuses_like_the_script(tmp_path, actions):
    proj = make_project(tmp_path, SCRIPT.read_text(encoding="utf-8"))
    assert run_command(proj, ALLOWED_CALL, actions=actions).returncode == 0
    assert run_command(proj, bash("git diff --output=x"), actions=actions).returncode == 2
    assert run_command(proj, b"", actions=actions).returncode == 2
    assert run_command(proj, b"not json", actions=actions).returncode == 2


def test_the_wrapper_with_the_real_script_refuses_a_guarded_write_in_actions_only(tmp_path):
    proj = make_project(tmp_path, SCRIPT.read_text(encoding="utf-8"))
    call = write_event("Edit", ".claude/settings.json")
    assert run_command(proj, call, actions=True).returncode == 2
    assert run_command(proj, call, actions=False).returncode == 0
