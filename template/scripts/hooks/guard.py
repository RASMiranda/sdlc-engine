"""PreToolUse guard for this project (engine D-009). Standard library only; run as ``python3 -I``.

Claude Code sends one tool call as JSON on stdin. Exit 0 lets the call go on to the permission rules; exit 2 refuses it
and shows stderr to the agent. Input the guard cannot read, and any failure of its own, is refused.

In GitHub Actions it also refuses writes outside the project and to itself, ``.claude/`` and ``.git/``. Elsewhere it only
checks the input, ``git --output`` and ``git diff --no-index``.

It is a pattern match, not a sandbox. It is a protected path: only a person changes it.
"""
import json
import os
import re
import sys

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

# A shell command in GitHub Actions that names a guarded target ...
TARGET = re.compile(r"\.git(?![\w-])|\.claude(?![\w-])|scripts/hooks|guard\.py", re.I)
# ... is refused when it also looks like it writes.
WRITES = re.compile(
    r">|\b(tee|cp|mv|rm|rmdir|ln|install|truncate|dd|touch|chmod|python[\d.]*|perl|ruby|node)\b"
    r"|\bsed\b[^;&|\n]*\s(-[A-Za-z]*i|--in-place)|\b(ba|z|da)?sh\s+-[A-Za-z]*c\b"
    r"|\bgit\b[^;&|\n]*\b(checkout|restore)\b")


class Refused(Exception):
    pass


def check_command(command, in_actions):
    text = re.sub(r"[\"'\\]", "", command)                 # --out""put is --output to the shell
    git = re.search(r"\bgit\b", text)
    if git and re.search(r"\b(diff|log)\b", text) and re.search(r"(?<![\w-])--out(p(ut?)?)?(?![\w-])", text):
        raise Refused("git --output writes a file")
    if git and re.search(r"\bdiff\b", text) and re.search(r"(?<![\w-])--no-index(?![\w-])", text):
        raise Refused("git diff --no-index reads files outside the repository")
    if not in_actions:
        return
    if re.search(r"\bgit\b[^;&|\n]*\sconfig\b", text):      # writes .git/config without naming it
        raise Refused("git config during a run")
    if TARGET.search(text) and WRITES.search(text):
        raise Refused("a write to the guard, the agent settings or .git during a run")


def check_write(args, cwd, root):
    path = args.get("file_path", args.get("notebook_path"))
    if not isinstance(path, str) or not path:
        raise Refused("a write with no path")
    root = os.path.realpath(root)
    given = os.path.join(cwd, path)
    real = os.path.realpath(given)                          # follows symlinks, then resolves ".."
    if not real.startswith(root.rstrip(os.sep) + os.sep):
        raise Refused("a write outside the project")
    # Where the write lands, and the name as given (a guarded name may itself be a symlink).
    for target in (real, os.path.normpath(given)):
        names = os.path.relpath(target, root).lower().split(os.sep)
        if names[0] in (".claude", ".git") or names == ["scripts", "hooks", "guard.py"]:
            raise Refused("a write to the guard, the agent settings or .git during a run")


def check(event, root, in_actions):
    if not isinstance(event, dict) or not isinstance(event.get("tool_name"), str):
        raise Refused("a tool call the guard cannot read")
    tool, args = event["tool_name"], event.get("tool_input")
    if tool != "Bash" and tool not in WRITE_TOOLS:
        return
    if not isinstance(args, dict):
        raise Refused("a tool call the guard cannot read")
    if tool == "Bash":
        if not isinstance(args.get("command"), str):
            raise Refused("a shell call with no command")
        check_command(args["command"], in_actions)
    elif in_actions:
        check_write(args, event.get("cwd") or root, root)


def main():
    try:
        here = os.path.dirname(os.path.realpath(__file__))
        root = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.join(here, "..", "..")
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        check(event, root, os.environ.get("GITHUB_ACTIONS") == "true")
    except Refused as why:
        print(f"Refused by scripts/hooks/guard.py: {why}.", file=sys.stderr)
        return 2
    except BaseException as error:                          # exit 1 would not block the call
        print(f"Refused: scripts/hooks/guard.py failed ({type(error).__name__}).", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
