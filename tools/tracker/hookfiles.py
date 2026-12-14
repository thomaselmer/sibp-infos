#!/usr/bin/env python3
"""Hook entries in Claude Code `settings.json`, Codex `config.toml` and a git pre-commit hook.

One implementation for `install.py` (the repository's files) and for user-level installs that call it from outside.
It also names what the repository install writes (TOP, the settings files, `install_marker`), and `guard_installed`
tells `guard.py` whether a checkout has that install's guard entry (then the guard steps aside in a session started
in that checkout).
An entry is found by a regex <marker> on its command, so a differently quoted or moved command is updated, not
duplicated; an existing entry gets the current matcher and command. A file is written only when something changed.

Usage:
    hookfiles.py upsert claude|codex <file> <event> <matcher> <marker regex> <command> <comment>
    hookfiles.py pre-commit <hook file> <checker path from the top level> <mark line> <label> [<tracker check path>]
    hookfiles.py matcher guard|session claude|codex
    hookfiles.py guard-command claude|codex <repository> <tracker folder from the top level>
Prints the status: added, updated or same; `pre-commit` prints foreign for a hook without <mark line> and leaves it;
`matcher` prints the hook matcher of the guard (PreToolUse) or the session-start check for the tool;
`guard-command` the guard's hook command for the repository at its absolute path (`guard_command`; the user-level
install of `scripts/skills.sh install-hooks`).
Exit codes: 0 done; 1 a file cannot be read (nothing written); 2 wrong usage.
"""
import json
import os
import re
import sys

from tasklib import TRACKER_HEAD

CLAUDE, CODEX = "claude", "codex"
TIMEOUT = 10
# Hook matchers per tool: the guard's PreToolUse tools (the guard itself decides per tool name) and the session start.
MATCHERS = {"guard": {CLAUDE: "Agent|Workflow|Bash|Edit|Write|NotebookEdit", CODEX: "spawn_agent|Agent|Bash"},
            "session": {CLAUDE: "startup|resume", CODEX: "startup|resume"}}


# What the repository install writes: hook commands find the repository from the session (committed install) or by
# its absolute path (offered install), never from the shell's folder (`run_if_present`); a guard entry is found by its
# marker (it does not name the folder, so a moved folder still counts). The guard entry may sit in the shared or the
# personal Claude Code settings file, or in the Codex config, of a checkout's top level. TOP starts the hook commands
# of older installs and the call a person adds to a pre-commit hook by hand (`install.py`).
TOP = "$(git rev-parse --show-toplevel)"
CLAUDE_SHARED_FILE, CLAUDE_PERSONAL_FILE = ".claude/settings.json", ".claude/settings.local.json"
CLAUDE_SETTINGS_FILES = (CLAUDE_SHARED_FILE, CLAUDE_PERSONAL_FILE)
CODEX_CONFIG_FILE = ".codex/config.toml"


def install_marker(script):
    """Regex for a hook command of the repository install that runs <script>: in some folder below the top level
    (older installs), or in the shape `run_if_present` writes: below the repository the committed install looks up
    (`$d`), or by the absolute path of the offered install. Only that shape counts, so a foreign hook that runs some
    other `guard.py` is neither replaced nor taken for the install. The command must sit in the file as written: in
    Codex TOML a literal string, which it always is, since the install refuses `'` in its paths (`toml_string`)."""
    name = re.escape(script)
    return (re.escape(f"{TOP}/") + r"([^\s'\"]*/)?" + name
            + r'|\[ -n "\$d" \] && \[ -f "\$d/([^"]*/)?' + name + '"'
            + r'|\[ -f "/[^"]*/' + name + r'" \] && exec ')


GUARD_MARKER = install_marker("guard.py")  # also finds the command of an install before `--tool`


def guard_command(folder, tool, top=None):
    """The guard's hook command of the repository install in the settings file of `tool` (`run_if_present`): the
    tracker folder <folder> in the session's repository, or below `top` (the offered install), and `--tool <tool>`,
    so the guard knows the session's tool without inferring it."""
    return run_if_present(f"{folder}/guard.py", f"--tool {tool}", "the command is not guarded", top)


# The committed install's repository: the session's (Claude Code names it in CLAUDE_PROJECT_DIR; Codex runs hook
# commands in the session's folder, developers.openai.com/codex/hooks), its superproject first, never the folder a
# command moved the shell to. Two git calls: one call printing both lines would need a newline split in sh, and a
# `| while read` loop would hand the guard git's output instead of the hook input.
SESSION_TOPS = ('"$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-superproject-working-tree 2>/dev/null)" '
                '"$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel 2>/dev/null)"')


def tracker_lookup(repo):
    """sh code that sets `t` to the tracker folder of the repository whose top level is <repo> (a quoted sh word):
    the checkout whose branch is `tracker` (W-107), empty when there is none. Like tasklib.tracker_folder (a test pins
    them together) it reads the `HEAD` files of <repo>'s own git folder and of the common one with its linked
    worktrees, found from `<repo>/.git` (a folder, or a file naming the git folder whose `commondir` names the common
    one), and runs no git. Uses the variables tg (git folder), to (<repo>'s own), th (a HEAD file), tl (a line read)
    and t."""
    return (f'tg={repo}/.git; t=; '
            f'if [ -f "$tg" ]; then IFS= read -r tl < "$tg"; tg="${{tl#gitdir: }}"; '
            f'case "$tg" in /*) ;; *) tg={repo}/"$tg" ;; esac; fi; '
            'tg="$(cd "$tg" 2>/dev/null && pwd -P)"; to="$tg"; '
            'if [ -f "$tg/commondir" ]; then IFS= read -r tl < "$tg/commondir"; '
            'case "$tl" in /*) tg="$tl" ;; *) tg="$tg/$tl" ;; esac; tg="$(cd "$tg" 2>/dev/null && pwd -P)"; fi; '
            'for th in "$to/HEAD" "$tg/HEAD" "$tg"/worktrees/*/HEAD; do '
            f'[ -n "$tg" ] && [ -f "$th" ] && read -r tl < "$th" && [ "$tl" = "{TRACKER_HEAD}" ] || continue; '
            f'if [ "$th" = "$to/HEAD" ]; then t={repo}; '
            'elif [ "$th" = "$tg/HEAD" ]; then case "$tg" in */.git) t="${tg%/.git}" ;; esac; '
            'else IFS= read -r tl < "${th%/HEAD}/gitdir" || continue; '
            'case "$tl" in /*) ;; *) tl="${th%/HEAD}/$tl" ;; esac; t="${tl%/.git}"; fi; '
            '[ -n "$t" ] && [ -d "$t" ] && break; t=; done; ')


def run_tracker_copy(repo, rel, args):
    """sh code that runs the tracker folder's copy `<tracker>/<rel> <args> --root <repo>` when the repository at
    <repo> (a quoted sh word) has a tracker folder holding <rel>; otherwise it goes on to the next command."""
    return f'{tracker_lookup(repo)}[ -n "$t" ] && [ -f "$t/{rel}" ] && exec python3 "$t/{rel}" {args} --root {repo}; '


def run_if_present(rel, args, if_missing, top=None):
    """A hook command that runs `python3 <repository>/<rel> <args>`: the repository is `top` (the offered install
    writes its absolute path; personal files, never committed) or, without it, the first of SESSION_TOPS that holds
    <rel>. When the repository has a tracker folder holding <rel> (W-114), that copy runs instead, with
    `--root <repository>`, so it judges with the session checkout's config and documents. When no copy is found, it
    says so on stderr (<if_missing>: what that means) and passes, since a hook that cannot start its script would
    refuse every call. The script's own exit code and output are kept."""
    if top:
        script, tracker_first = f"{top}/{rel}", run_tracker_copy(f'"{top}"', rel, args)
        return (f'{tracker_first}[ -f "{script}" ] && exec python3 "{script}" {args}; '
                f'echo "tracker hook: {script} not found; {if_missing}" >&2')
    tracker_first = run_tracker_copy('"$d"', rel, args)
    return (f'for d in {SESSION_TOPS}; do if [ -n "$d" ]; then {tracker_first}'
            f'fi; [ -n "$d" ] && [ -f "$d/{rel}" ] && exec python3 "$d/{rel}" {args}; done; '
            f'echo "tracker hook: {rel} not found in the session repository; {if_missing}" >&2')


class Failure(Exception):
    pass


def read(path, missing=""):
    """The file's text; <missing> when it does not exist."""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return missing


def write_atomic(path, text, executable=False):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    if executable:
        os.chmod(tmp, 0o755)
    os.replace(tmp, path)


def toml_string(s):
    """A TOML string for `s`: a literal string when it can be one, otherwise a basic string."""
    if "'" not in s and not any(c < " " for c in s):
        return f"'{s}'"
    return json.dumps(s)  # a JSON string with only ASCII escapes is a valid TOML basic string


def claude_entries(groups, marker):
    """(group, hook) of every hook in the `<event>` groups of a settings file whose command matches <marker>."""
    return [(g, h) for g in groups for h in g.get("hooks", []) if re.search(marker, h.get("command", ""))]


def upsert_claude(text, event, matcher, marker, command, name="settings.json"):
    """Settings JSON with the hook entry added or updated; (new text, status)."""
    try:
        settings = json.loads(text) if text.strip() else {}
        groups = settings.setdefault("hooks", {}).setdefault(event, [])
        ours = claude_entries(groups, marker)
    except (ValueError, AttributeError, TypeError) as e:
        raise Failure(f"{name} cannot be read ({e}); fix it by hand and run again")
    if ours:
        group, hook = ours[0]
        if (group.get("matcher"), hook.get("command")) == (matcher, command):
            return text, "same"
        group["matcher"], hook["command"] = matcher, command
        status = "updated"
    else:
        groups.append({"matcher": matcher, "hooks": [{"type": "command", "command": command, "timeout": TIMEOUT}]})
        status = "added"
    return json.dumps(settings, indent=2) + "\n", status


HEADER = re.compile(r"^\s*\[\[?\s*([^\[\]]+?)\s*\]\]?\s*(#.*)?$")
KEY = r"^(\s*){}\s*="


def parse_toml(text, name, problem="cannot be read"):
    """Refuses text that is no valid TOML (checked when tomllib, Python 3.11+, is available)."""
    try:
        import tomllib
    except ImportError:
        return
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise Failure(f"{name} {problem} ({e}); fix it by hand and run again")


def find_codex_entry(lines, event, marker):
    """(group header line, command line) of the first `<event>` hook whose command matches <marker>, or None."""
    table, group = None, None
    for i, line in enumerate(lines):
        header = HEADER.match(line)
        if header:
            table = header.group(1)
            if table == f"hooks.{event}":
                group = i
        elif table == f"hooks.{event}.hooks" and group is not None and re.match(KEY.format("command"), line) \
                and re.search(marker, line):
            return group, i
    return None


def upsert_codex(text, event, matcher, marker, command, comment, name="config.toml"):
    """Codex config TOML with the hook entry added or updated; (new text, status)."""
    parse_toml(text, name)
    lines = text.splitlines()
    found = find_codex_entry(lines, event, marker)
    if found is None:
        if text and not text.endswith("\n"):
            text += "\n"
        sep = "\n" if text and not text.endswith("\n\n") else ""
        new_text = (text + sep + f"# {comment}\n[[hooks.{event}]]\nmatcher = {json.dumps(matcher)}\n"
                    f"[[hooks.{event}.hooks]]\ntype = \"command\"\ncommand = {toml_string(command)}\n"
                    f"timeout = {TIMEOUT}\n")
        status = "added"
    else:
        group, at = found
        new = lines[:]
        new[at] = re.match(KEY.format("command"), lines[at]).group(1) + f"command = {toml_string(command)}"
        end = next((i for i in range(group + 1, len(lines)) if HEADER.match(lines[i])), len(lines))
        m = next((i for i in range(group + 1, end) if re.match(KEY.format("matcher"), lines[i])), None)
        if m is None:
            new.insert(group + 1, f"matcher = {json.dumps(matcher)}")
        else:
            new[m] = re.match(KEY.format("matcher"), lines[m]).group(1) + f"matcher = {json.dumps(matcher)}"
        if new == lines:
            return text, "same"
        new_text, status = "\n".join(new) + "\n", "updated"
    parse_toml(new_text, name, "would no longer be valid TOML after the update; nothing written")
    return new_text, status


def has_claude_entry(path, event, marker):
    """True when the Claude Code settings file at `path` holds an `<event>` hook whose command matches <marker>. A
    file that is missing or cannot be read holds none."""
    try:
        text = read(path)
        groups = (json.loads(text) if text.strip() else {}).get("hooks", {}).get(event, [])
        return bool(claude_entries(groups, marker))
    except (ValueError, AttributeError, TypeError, OSError):
        return False


def guard_installed(top):
    """True when the checkout at `top` has the install's guard entry in a Claude Code settings file (shared or
    personal). Reads at most these files. Only Claude Code names the checkout a session started in, so only its
    settings decide whether a repository's guard runs in a session."""
    return any(has_claude_entry(os.path.join(top, name), "PreToolUse", GUARD_MARKER) for name in CLAUDE_SETTINGS_FILES)


def updated_text(tool, path, entries):
    """The settings file of `tool` at `path` with each (event, matcher, marker, command, comment) added or updated;
    (new text, one status per entry). Writes nothing."""
    text, statuses = read(path), []
    for event, matcher, marker, command, comment in entries:
        if tool == CLAUDE:
            text, status = upsert_claude(text, event, matcher, marker, command, path)
        else:
            text, status = upsert_codex(text, event, matcher, marker, command, comment, path)
        statuses.append(status)
    return text, statuses


def write_if_changed(path, text, statuses):
    if any(s != "same" for s in statuses):
        write_atomic(path, text)


def upsert_file(tool, path, entries):
    """`updated_text`, written when something changed; the statuses."""
    text, statuses = updated_text(tool, path, entries)
    write_if_changed(path, text, statuses)
    return statuses


def pre_commit_body(checker, mark, label, tracker_check=None):
    """A pre-commit hook that runs `<top>/<checker> --pre-commit --root <top>` (the tracker folder's copy first,
    `run_tracker_copy`) and never blocks a commit when it cannot run. A commit made in the tracker folder itself
    runs `<tracker_check>` (the tracker tooling's `check_tasks.py`, its path from the top level as the installer
    knows it) when given and <checker> is not there (W-117: ai-workspace's `scripts/pre_commit.py` lies only on the
    working branches). `$t` is the tracker folder, set by tracker_lookup."""
    in_tracker = (f'[ "$t" = "$top" ] && [ -f "$t/{tracker_check}" ] && '
                  f'exec python3 "$t/{tracker_check}" --pre-commit --root "$top"\n') if tracker_check else ""
    return f"""#!/bin/sh
{mark}
skip() {{ echo "{label}: $1; task lists not checked" >&2; exit 0; }}
command -v python3 >/dev/null 2>&1 || skip "python3 not found"
top="$(git rev-parse --show-toplevel)" || skip "no repository top level"
{run_tracker_copy('"$top"', checker, "--pre-commit")}
{in_tracker}[ -f "$top/{checker}" ] || skip "{checker} not found"
exec python3 "$top/{checker}" --pre-commit --root "$top"
"""


def install_pre_commit(path, checker, mark, label, tracker_check=None):
    """Writes the pre-commit hook at `path`; a hook without `mark` is left alone. Status: added, updated, same,
    foreign."""
    existing = read(path, missing=None)
    body = pre_commit_body(checker, mark, label, tracker_check)
    if existing is None:
        status = "added"
    elif mark not in existing:
        return "foreign"
    elif existing == body:
        return "same"
    else:
        status = "updated"
    write_atomic(path, body, executable=True)
    return status


def main(argv):
    try:
        if len(argv) == 9 and argv[1] == "upsert" and argv[2] in (CLAUDE, CODEX):
            tool, path, event, matcher, marker, command, comment = argv[2:]
            print(upsert_file(tool, path, [(event, matcher, marker, command, comment)])[0])
        elif len(argv) in (6, 7) and argv[1] == "pre-commit":
            print(install_pre_commit(*argv[2:]))
        elif len(argv) == 4 and argv[1] == "matcher" and argv[2] in MATCHERS and argv[3] in (CLAUDE, CODEX):
            print(MATCHERS[argv[2]][argv[3]])
        elif len(argv) == 5 and argv[1] == "guard-command" and argv[2] in (CLAUDE, CODEX):
            print(guard_command(argv[4], argv[2], argv[3]))
        else:
            print(__doc__.split("Usage:")[1].split("Prints")[0].rstrip(), file=sys.stderr)
            return 2
    except Failure as e:
        print(f"hookfiles: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
