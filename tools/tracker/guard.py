#!/usr/bin/env python3
"""PreToolUse guard for Claude Code and Codex: refuses steps that skip the workflow.

Reads the hook JSON on stdin and prints the deny JSON (`hookSpecificOutput.permissionDecision: "deny"`) or nothing.
Both tools send `tool_name`, `tool_input` and `cwd` and accept the same deny JSON; they differ in the tool names
(Claude Code: Agent, Workflow; Codex: spawn_agent, alias Agent), so one script serves both.
A broken guard is noticed, not silent: an internal error or unreadable input is reported as a deny, except on the
shell tool outside a recognised merge and on a file tool, where the call passes and the problem goes to stderr (the
guard stays repairable and never blocks every edit).
Usage: guard.py [--root <repository>] [--tool claude|codex] < hook.json
A bad argument is left out with a note on stderr, never an exit code (that would block every tool call). `--tool`,
which the installers write into their hook commands, is accepted and ignored: nothing here depends on the session.
The repository (task files, ID prefixes, deciders, its name in messages) is described by `tracker.toml` at its root:
`--root`, or else the nearest folder above this script that holds one.

This script reads the hook input and asks the checks of the tool (CHECKS); each topic is a module beside it, described
in its docstring:
    guard_spawns    an implementer's ticket is ready to start (Agent / Workflow / spawn_agent)
    guard_merges    `git merge` brings in or meets only reviewed work (Bash)
    guard_tracker   nothing but task.py writes into a tracker folder (Bash, Edit / Write / NotebookEdit) or pushes
                    other work to its branch (Bash)
    guard_shell     reading shell commands, for the two above
    guard_repos     which repository, config and ticket entry judge a call
Cheap start: a topic module is imported only when its check runs. A shell command that mentions no `git ... merge` or
`git ... push` and (in it or its cwd) no `-tracker` beside a possible write loads none of them, nor subprocess or
tasklib.
"""
import importlib
import json
import os
import re
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))

# Named in a command or its cwd before a tracker-folder write is looked for (the folder is `<checkout>-tracker`).
TRACKER_HINT = "-tracker"
# What every write form of guard_tracker.shell_write contains: a form added there needs its word here, else it is never
# looked for. Compiled only for a command that names TRACKER_HINT.
WRITE_HINT = (r">|\btee\b|\s-\w*i|--in-place|\b(?:cp|mv|rm|install|truncate|dd|git|touch|ln|patch)\b|"
              r"open\(|write_text\(|write_bytes\(|writeFileSync\(")
SPAWN_TOOLS = ("Agent", "Workflow", "spawn_agent")
FILE_TOOLS = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}  # Claude Code: the path key

Event = namedtuple("Event", "tool tool_input cwd root")  # root: the repository root given by --root, or None


def topic(name):
    """The topic module `name` beside this script, imported on first use."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    return importlib.import_module(name)


def mentions(command, subcommand):
    """Whether `command` names `git` and behind it the word `subcommand`: the cheap check before any parsing."""
    git = re.search(r"\bgit\b", command)
    return git is not None and re.search(rf"\b{subcommand}\b", command[git.end():]) is not None


def text_input(event, key):
    """The non-empty text under `key` of the tool input, or None."""
    value = event.tool_input.get(key) if isinstance(event.tool_input, dict) else None
    return value if isinstance(value, str) and value else None


def check_spawn(event):
    """[Reason] of a spawn."""
    return topic("guard_spawns").check_spawn(event)


def check_shell(event):
    """[Reason] of a shell command: each topic is asked only when the command can concern it (the hints above)."""
    command, reasons = text_input(event, "command"), []
    if command is None:
        return reasons
    if mentions(command, "merge"):
        reasons += topic("guard_merges").check_merge(event, command)
    if (TRACKER_HINT in command or TRACKER_HINT in (event.cwd or "")) and re.search(WRITE_HINT, command):
        reasons += topic("guard_tracker").check_shell_write(event, command)
    if not reasons and mentions(command, "push"):  # it can reach the tracker branch from any checkout
        reasons += topic("guard_tracker").check_push(event, command)
    return reasons


def check_file_tool(event):
    """[Reason] of a file tool (FILE_TOOLS)."""
    path = text_input(event, FILE_TOOLS[event.tool])
    return [] if path is None else topic("guard_tracker").check_tracker_edit(event, path)


# tool name -> its check: takes the Event, returns [guard_repos.Reason]
CHECKS = {**dict.fromkeys(SPAWN_TOOLS, check_spawn), "Bash": check_shell, **dict.fromkeys(FILE_TOOLS, check_file_tool)}


def label_and_who(root):
    """How messages name this guard and the deciders (guard_repos.wording). Never fails: when a module or the config
    cannot be read, the label says "tracker guard" and the decider is "the person you work for"."""
    try:
        w = topic("guard_repos").wording(root)
        return w.label, w.who
    except Exception:  # noqa: BLE001 — the wording of a broken guard must never fail
        return f"tracker guard ({os.path.abspath(__file__)})", "the person you work for"


def refusal(root, reasons):
    """The deny text of [Reason]: each repository's reasons under its guard's label (its name), the
    guard's own repository first."""
    by_root = {root: []}
    for at, reason in reasons:
        by_root.setdefault(at, []).append(reason)
    return "\n".join(f"{label_and_who(at)[0]}:\n" + "\n".join(rs) for at, rs in by_root.items() if rs)


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def parse_args(argv):
    """(root, ignored): the `--root` value or None (then the nearest folder above this script with a `tracker.toml`),
    and the arguments left out. `--tool <tool>` of installed hook commands is accepted without effect. A bad argument
    never stops the guard (an exit code would block every tool call): an unknown option, a stray word or an option
    without a value is left out."""
    argv = sys.argv[1:] if argv is None else argv
    values, ignored, i = {"--root": None, "--tool": None}, [], 0
    while i < len(argv):
        if argv[i] in values and i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            values[argv[i]] = argv[i + 1]
            i += 2
        else:
            ignored.append(argv[i])
            i += 1
    return values["--root"], ignored


def fail(root, error, may_pass, hint):
    """A broken guard: deny, unless it is a shell command that is no recognised merge or a file tool (`may_pass`
    without `hint`; then it passes and says so: a broken guard must not block every edit)."""
    label, who = label_and_who(root)
    if may_pass and not hint:
        print(f"{label}: internal error, tool call passed: {error}", file=sys.stderr)
        return
    deny(f"{label} internal error: {error}. Report this to {who}; do not work around the guard.")


def main(argv=None):
    root, ignored = parse_args(argv)
    if ignored:
        print(f"{os.path.abspath(__file__)}: ignored argument(s): {' '.join(ignored)}", file=sys.stderr)
    root = os.path.abspath(root) if root else None
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("the hook input is not a JSON object")
    except ValueError as e:
        shell = re.search(r'"tool_name"\s*:\s*"Bash"', raw) is not None
        fail(root, f"unreadable input ({e})", shell, mentions(raw, "merge"))
        return 0
    tool = data.get("tool_name") or ""
    check = CHECKS.get(tool)
    if check is None:
        return 0
    try:
        event = Event(tool, data.get("tool_input"), data.get("cwd") or os.getcwd(), root)
        reasons = check(event)
        if reasons:
            deny(refusal(root, reasons))
    except Exception as e:  # noqa: BLE001 — a broken guard must be noticed, not let everything through
        hint = tool == "Bash" and mentions(json.dumps(data.get("tool_input")), "merge")
        fail(root, f"{type(e).__name__}: {e}", tool == "Bash" or tool in FILE_TOOLS, hint)
    return 0


if __name__ == "__main__":
    sys.exit(main())
