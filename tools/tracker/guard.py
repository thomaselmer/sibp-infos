#!/usr/bin/env python3
"""PreToolUse guard for Claude Code and Codex: refuses steps that skip the workflow.

Reads the hook JSON on stdin and prints the deny JSON (`hookSpecificOutput.permissionDecision: "deny"`) or nothing.
Both tools send `tool_name`, `tool_input` and `cwd` and accept the same deny JSON; they differ in the tool names
(Claude Code: Agent, Workflow; Codex: spawn_agent, alias Agent), so one script serves both.
A broken guard is noticed, not silent: an internal error or unreadable input is reported as a deny, except on the
shell tool outside a recognised merge, where the command passes and the problem goes to stderr (the guard stays
repairable). Usage: guard.py [--root <repository>] [--tool claude|codex] < hook.json
A bad argument is left out with a note on stderr, never an exit code (that would block every tool call).
The installers write `--tool` with the tool whose settings file holds the hook; without it (an older install) the
session's tool is inferred from the hook input (session_tool).
The repository (task files, ID prefixes, deciders, its name in messages) is described by `tracker.toml` at its root:
`--root`, or else the nearest folder above this script that holds one.
Cheap start: a shell command that does not mention `git ... merge` exits before subprocess or tasklib is imported.

Checks run per tool name (CHECKS); each takes the Event and returns a deny reason or None:
    spawn check   Agent / Workflow / spawn_agent: every `Ticket: [<project>] <letters>-<n>` line found in any
                  string of tool_input (any prefix; an ID the repository does not use has no entry) must name an entry
                  that is `ready` or later with a grilled-or-later spec, or that carries a decider's override.
    merge check   Bash (Claude Code and Codex, `tool_input.command`): a command running `git merge` (also behind
                  env/time/command/xargs, in groups, `bash -c`, by full path) is refused while any ticket in any
                  TASKS.md is `merged` on the branch it merges into or on a branch it merges in, and not yet
                  `reviewed`. The branch is that of the merge's working directory (cwd of the hook, moved by
                  `cd <dir>` and `git -C <dir>`; changed by `git switch|checkout <branch>` earlier in the command).
                  A directory or branch the guard cannot work out is refused.
    step aside    A spawn (by its cwd) or merge (by its directory) inside another git repository whose top level has a
                  `tracker.toml` that loads as a valid config passes when the session's own checkout (the folder a
                  Claude Code session started in, `CLAUDE_PROJECT_DIR`, if it is a checkout's top level; a session
                  started in a subfolder counts as none) is a checkout of that repository and has its own guard
                  installed for Claude Code (the install's guard entry in its `.claude/settings.json` or
                  `.claude/settings.local.json`): that guard runs in the session and judges. Otherwise this guard judges
                  it with that repository's config (task files, prefixes, deciders, name in the refusal), so a fresh
                  worktree is never unjudged. A Codex session, or a Claude Code session without `CLAUDE_PROJECT_DIR`,
                  names no checkout of its own: there this guard never steps aside (judged possibly twice, never not at
                  all). A submodule belongs to its superproject (its `tracker.toml` counts); a `Ticket: <project> <id>`
                  line whose project's source repository (the config's `local_paths` table) is such a repository follows
                  the same rule for that checkout (of several source repositories of one project, one whose guard steps
                  in is enough to step aside). A judged ticket is looked up as that repository's guard would: in the
                  named project, else in the project of the cwd. The guard's own repository and its worktrees, and
                  repositories without a valid config, are judged with the guard's own config.
"""
import importlib
import json
import os
import re
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))

PATH_ROW_RE = re.compile(r"^\|\s*(?P<item>[^|]+?)\s*\|\s*`(?P<path>[^`]+)`\s*\|")


# `Ticket: [<project>] <letters>-<n>`: any prefix, so an ID this repository does not use (a `W-` ID in a `T-`-only
# repository) is judged as "no entry" instead of being skipped.
TICKET_RE = re.compile(r"\bTicket:[ \t]*(?:(?P<project>[A-Za-z0-9][\w.-]*)[ \t]+)?(?P<id>[A-Za-z]+-\d+)\b")


def way_forward(root):
    w = wording(root)
    return (f"Way forward: report this to {w.who}. The ticket needs [status: ready] or later and a spec whose "
            f"header status is grilled or later, or {w.who} writes [override: {w.marker_name} <date> "
            f"\"<their words>\"] into the entry. Agents never write an override themselves.")


Event = namedtuple("Event", "tool tool_input cwd root session")  # root: the repository root given by --root, or None
CLAUDE, CODEX = "claude", "codex"  # the session's tool (Session.tool); a test pins them to hookfiles' names
# The session that sent the hook input: its tool and the folder it started in (None when unknown: always for Codex).
Session = namedtuple("Session", "tool start_dir")
START_VARIABLE = "CLAUDE_PROJECT_DIR"  # Claude Code: the project root where the session started (hook environment)


def session_tool(data, tool=None):
    """The tool whose session sent the hook input: `tool` (the `--tool` argument) when given; else, for an install
    without it, Codex when the tool is its `spawn_agent` or the input carries Codex's `turn_id` (Claude Code sends
    none), else Claude Code."""
    if tool:
        return tool
    return CODEX if data.get("tool_name") == "spawn_agent" or "turn_id" in data else CLAUDE


def session_of(tool):
    """The Session of `tool`; its start folder only for Claude Code, from START_VARIABLE (a Codex process may have
    inherited that variable from a Claude Code session, so it does not count there)."""
    if tool != CLAUDE:
        return Session(tool, None)
    start_dir = os.environ.get(START_VARIABLE)
    return Session(tool, start_dir if start_dir else None)


def _lazy_import(name):
    """The sibling module <name>, imported on first use (a shell command that is no merge never needs it)."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    return importlib.import_module(name)


def _tasklib():
    return _lazy_import("tasklib")


_CONFIGS = {}


def config_of(root):
    """The Config of `root` (None: the nearest folder above this script with a `tracker.toml`), loaded once per
    hook call. Raises tasklib.ConfigError."""
    if root not in _CONFIGS:
        _CONFIGS[root] = _tasklib().find_config(root, HERE)
    return _CONFIGS[root]


def repo_top(directory):
    """The top-level folder of the git repository holding `directory` (the nearest folder above with `.git`, a
    folder or a worktree's file), or None. Reads the file system only: no subprocess."""
    if not directory:
        return None
    return _tasklib().find_up(os.path.realpath(directory), ".git", os.path.exists)


def repo_identity(top):
    """What the repository at `top` and its worktrees have in common: its common git folder. A `.git` file without a
    readable `gitdir:` line stands for itself."""
    folders = _tasklib().git_folders(top)
    return folders[1] if folders else os.path.realpath(os.path.join(top, ".git"))


_OWN_IDENTITY = {}


def own_identity(root):
    """The repository identity of the guard's own repository (`root`, or the nearest tracker.toml folder above this
    script), computed once per hook call; None when there is none. Raises tasklib.ConfigError like `config_of`."""
    if root not in _OWN_IDENTITY:
        own_root = root or _tasklib().find_root(HERE)
        if own_root is None:
            config_of(root)  # raises the "no tracker.toml" error
        top = repo_top(own_root)
        _OWN_IDENTITY[root] = None if top is None else repo_identity(top)
    return _OWN_IDENTITY[root]


_OWN_CONFIGS = {}


def has_own_config(top):
    """True when the repository at `top` has a `tracker.toml` at its top level that loads as a valid config."""
    if top not in _OWN_CONFIGS:
        tasklib = _tasklib()
        ok = os.path.isfile(os.path.join(top, tasklib.CONFIG_FILE))
        if ok:
            try:
                tasklib.load_config(top)
            except tasklib.ConfigError:
                ok = False
        _OWN_CONFIGS[top] = ok
    return _OWN_CONFIGS[top]


def is_submodule(top):
    """True when `top/.git` is a file pointing into a superproject's `.git/modules/`."""
    folders = None if os.path.isdir(os.path.join(top, ".git")) else _tasklib().git_folders(top)
    return folders is not None and "/modules/" in folders[0].replace(os.sep, "/")


_INSTALLED = {}


def guard_installed(top):
    """True when the checkout at `top` has its repository's own guard installed for Claude Code
    (hookfiles.guard_installed), read once per hook call. hookfiles is imported only here: on paths that already
    resolved a repository."""
    if top not in _INSTALLED:
        _INSTALLED[top] = _lazy_import("hookfiles").guard_installed(top)
    return _INSTALLED[top]


_CONFIGURED_TOPS = {}


def configured_top(directory):
    """The top level of the git repository holding `directory` that has a valid `tracker.toml` (for a submodule:
    its superproject's, or one above it), or None. A `tracker.toml` that does not load counts as none."""
    if directory not in _CONFIGURED_TOPS:
        top = repo_top(directory)
        while top is not None and not has_own_config(top):
            top = repo_top(os.path.dirname(top)) if is_submodule(top) else None
        _CONFIGURED_TOPS[directory] = top
    return _CONFIGURED_TOPS[directory]


def steps_in(top, session):
    """True when the guard of the repository at `top` runs in this Claude Code session and judges there: the
    session's own checkout (its start folder, which must be the checkout's top level: where Claude Code loads project
    settings from in a subfolder is not known) is a checkout of that repository with that guard installed in its
    Claude Code settings. A session without a start folder (Codex, or Claude Code without START_VARIABLE): False."""
    if not session.start_dir:
        return False
    own = os.path.realpath(session.start_dir)
    if configured_top(own) != own:
        return False
    return repo_identity(own) == repo_identity(top) and guard_installed(own)


# judging_root's answer when another guard judges: a marker of its own, so a missing `--root` (None, as in the
# installed hook commands) is never read as "step aside".
STEP_ASIDE = "\0step aside"


def judging_root(root, directory, session):
    """The repository root to judge `directory` with, or STEP_ASIDE when another guard judges there.
    `directory` in another git repository with a valid `tracker.toml` (configured_top): STEP_ASIDE when that
    repository's guard steps in for the `session` (steps_in), else that top level, so its config, task file and
    deciders judge. The guard's own repository (and its worktrees) and every other directory: `root` (as in
    Event.root, also None; no config of it is loaded here)."""
    top = configured_top(directory)
    if top is None:
        return root
    own = own_identity(root)
    if own is not None and repo_identity(top) == own:
        return root
    return STEP_ASIDE if steps_in(top, session) else top


Wording = namedtuple("Wording", "label who marker_name")


def wording(root):
    """How messages name this guard and the deciders, from the config of `root`: label `<name> guard (<path of this
    script>)`, who ("Andreas", "Andreas or Thomas") and the decider in a marker. Never fails: when the config or
    tasklib cannot be read, the label says "tracker guard" and the decider is "the person you work for"."""
    try:
        tasklib = _tasklib()
        config = config_of(root)
        marker_rules = tasklib.rules(config)
        return Wording(f"{config.name} guard ({tasklib.shown_path(os.path.abspath(__file__), config.root)})",
                       marker_rules.who, marker_rules.marker_name)
    except Exception:  # noqa: BLE001 — the wording of a broken guard must never fail
        return Wording(f"tracker guard ({os.path.abspath(__file__)})", "the person you work for", "<decider>")


def iter_strings(value):
    """Every string inside a JSON value (Codex does not document its spawn arguments, so all of them are searched)."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from iter_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from iter_strings(v)


def linked_worktree_identity(directory):
    """The common git folder of the linked worktree holding `directory`, or None when it lies in none (a main
    checkout, a submodule checkout or no repository)."""
    top = repo_top(directory)
    folders = _tasklib().git_folders(top) if top else None
    return folders[1] if folders and folders[0] != folders[1] else None


def project_of_cwd(config, cwd):
    """The project a working directory belongs to: the folder in the `*` place of a task-file row
    (`projects/<p>/` for `projects/*/TASKS.md`) when it lies inside one; else, inside a linked git worktree, the
    first row of the config's `local_paths` table whose repository it is a worktree of; else the longest path of
    that table containing it. Only rows whose item is `<p>` or `<p> (…)` with such a folder `<p>` count.
    Python twin of the session-start resolution outside this folder: keep both in step."""
    cwd = os.path.realpath(cwd) if cwd else ""
    bases = [os.path.join(os.path.realpath(config.root), row.around_star[0]).rstrip(os.sep)
             for row in config.task_files if row.around_star is not None]
    for base in bases:
        if cwd.startswith(base + os.sep):
            return cwd[len(base) + 1:].split(os.sep, 1)[0]
    rows = [(name, path) for name, path in local_path_rows(config)
            if any(os.path.isdir(os.path.join(b, name)) for b in bases)]
    worktree = linked_worktree_identity(cwd) if rows else None
    if worktree:
        for name, path in rows:
            if os.path.exists(os.path.join(path, ".git")) and repo_identity(path) == worktree:
                return name
    best, best_len = None, -1
    for name, path in rows:
        inside = cwd == path or cwd.startswith(path.rstrip(os.sep) + os.sep)
        if inside and len(path) > best_len:
            best, best_len = name, len(path)
    return best


_LOCAL_PATH_ROWS = {}


def local_path_rows(config):
    """[(item name without its `(…)` note, real path)] of every row of the config's `local_paths` table, read once
    per hook call; empty when the config has no table."""
    if config.root not in _LOCAL_PATH_ROWS:
        table = _tasklib().read_file(os.path.join(config.root, config.local_paths)) if config.local_paths else None
        _LOCAL_PATH_ROWS[config.root] = [
            (re.sub(r"\s*\(.*\)$", "", m.group("item")), os.path.realpath(m.group("path")))
            for m in map(PATH_ROW_RE.match, (table or "").splitlines()) if m]
    return _LOCAL_PATH_ROWS[config.root]


def project_judging_root(config, root, project, session):
    """The repository root to judge a `Ticket: <project> …` line with (see judging_root), independent of the order of
    the `local_paths` rows of `project`: STEP_ASIDE when any of them lies in a repository whose own guard steps in
    for the session, else the first source repository with a valid `tracker.toml`, else `root`."""
    judges = [judging_root(root, path, session) for name, path in local_path_rows(config) if name == project]
    if STEP_ASIDE in judges:
        return STEP_ASIDE
    return next((judge for judge in judges if judge != root), root)


def searched(config, tid, project):
    """Where `find_entry` looked for `tid`, for the "no entry" message."""
    places = []
    for row in config.rows_for(tid):
        if row.around_star is None:
            places.append(f"the root {row.pattern}" if "/" not in row.pattern else row.pattern)
        elif project:
            before, after = row.around_star
            places.append(f"{before}{project}{after}. If the ticket belongs to another project, name it in the line "
                          f"as `Ticket: <project> {row.prefix}<n>`")
        else:
            places.append(f"any project {row.around_star[1].lstrip('/')}")
    return " or ".join(places) or f"any task file (no task file of {config.name} takes the prefix of {tid})"


def judge_ticket(root, tid, project, parsed=None):
    """Deny reason for spawning an implementer for ticket `tid`, or None when it may start. With a `project` (named
    in the line or of the working directory) only that project is searched; with none, every project is.
    `root` is the hook's repository root (see config_of); `parsed` caches the parsed TASKS.md files across the
    tickets of one hook call."""
    tasklib = _tasklib()
    config = config_of(root)
    found = tasklib.find_entry(config, tid, project, parsed)  # raises AmbiguousEntry
    if found is None:
        return (f"{tid}: no entry in {searched(config, tid, project)}. Rule: a spawned implementer needs a ticket "
                f"entry. {way_forward(root)}")
    tf, entry = found
    if entry.override:
        return None
    where = os.path.relpath(tf.path, config.root)
    rule = "Rule: an implementer is spawned only for a ticket that is ready or later with a grilled spec."

    def refuse(msg):
        return f"{tid} ({where}): {msg}. {rule} {way_forward(root)}"

    if entry.status is None:
        return refuse("no status marker (plain task)")
    if tasklib.status_rank(entry.status.word) < tasklib.status_rank("ready"):
        return refuse(f"status '{entry.status.word}', not ready")
    gate = tasklib.spec_gate(tf, entry)
    return refuse(gate.reason) if gate else None


Reason = namedtuple("Reason", "root text")  # a deny reason and the repository root whose config judged it
# One ticket to look up: in the task files of `root`, in `project` (None: every project) or, with `of_cwd`, in the
# project of the hook's working directory under that root's config.
Lookup = namedtuple("Lookup", "root tid project of_cwd")


def check_spawn(event):
    """[Reason] of a spawn."""
    texts = [t for t in iter_strings(event.tool_input) if "Ticket:" in t]
    if not texts:
        return []
    tickets = []
    for text in texts:
        for m in TICKET_RE.finditer(text):
            key = (m.group("project"), m.group("id"))
            if key not in tickets:
                tickets.append(key)
    if not tickets:
        return []
    judge = judging_root(event.root, event.cwd, event.session)
    if judge is STEP_ASIDE:
        return []
    lookups = []
    for named, tid in tickets:
        if named is None:
            lookups.append(Lookup(judge, tid, None, True))
        elif judge != event.root:  # the cwd is another repository's checkout: the project is looked up there
            lookups.append(Lookup(judge, tid, named, False))
        else:
            other = project_judging_root(config_of(judge), event.root, named, event.session)
            if other is not STEP_ASIDE:
                lookups.append(Lookup(other, tid, named, False))
    tasklib = _tasklib()
    cwd_projects = {}  # root -> project of the cwd under its config, worked out once
    parsed = {}
    reasons = []
    for lookup in lookups:
        project = lookup.project
        if lookup.of_cwd:
            if lookup.root not in cwd_projects:
                cwd_projects[lookup.root] = project_of_cwd(config_of(lookup.root), event.cwd)
            project = cwd_projects[lookup.root]
        try:
            reason = judge_ticket(lookup.root, lookup.tid, project, parsed)
        except tasklib.AmbiguousEntry as e:
            reason = (f"{e}. Rule: the ticket must be found in exactly one TASKS.md. Way forward: write the "
                      f"project into the line (`Ticket: <project> {lookup.tid}`) or spawn from the project's "
                      "directory.")
        if reason:
            reasons.append(Reason(lookup.root, reason))
    return reasons


MERGE_HINT_RE = re.compile(r"\bgit\b.*\bmerge\b", re.DOTALL)  # cheap pre-check before any parsing
VAR_RE = re.compile(r"^\w+=")
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
MERGE_OPTS_WITH_VALUE = {"-m", "--message", "-F", "--file", "-s", "--strategy", "-X", "--strategy-option",
                         "--into-name"}
# options after which `git merge` ends, resumes or only prints help: no new code comes in
MERGE_NON_MERGING = {"--abort", "--quit", "--continue", "--help", "-h"}
WRAPPERS = {"env", "time", "command", "builtin", "exec", "nohup", "nice", "timeout", "xargs", "!", "{", "}"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
SWITCH_CREATE_OPTS = {"-b", "-B", "-c", "-C", "--orphan"}
UNKNOWN, DETACHED = "\0unknown", "\0detached"  # markers for the branch after `git switch -` or `--detach`
MERGE_WAY_FORWARD = ("Way forward: finish the review first (`/code-review`; write the review doc and set the "
                     "ticket to [status: reviewed <review doc> <date>]), then merge. Report this to {who}; "
                     "agents never mark a ticket reviewed without the review.")
UNRESOLVED_WAY_FORWARD = ("Way forward: run the merge from the repository directory itself (start the command "
                          "there, `cd` to a literal path, no variables or `cd -`).")
MergeCall = namedtuple("MergeCall", "directory switched sources")  # directory None: cannot be resolved


def split_commands(command):
    """A shell command as a list of simple commands, each a list of unquoted words. Splits on ; & | newline and
    parentheses outside quotes; an unbalanced quote runs to the end (the merge is still seen)."""
    commands, words, word, quote, i = [], [], None, None, 0

    def end_word():
        nonlocal word
        if word is not None:
            words.append(word)
            word = None

    while i < len(command):
        c = command[i]
        i += 1
        if quote:
            if c == quote:
                quote = None
            elif c == "\\" and quote == '"' and i < len(command):
                word += command[i]
                i += 1
            else:
                word += c
        elif c in "'\"":
            quote, word = c, word or ""
        elif c == "\\" and i < len(command):
            if command[i] != "\n":
                word = (word or "") + command[i]
            i += 1
        elif c in " \t":
            end_word()
        elif c in ";&|\n()":
            end_word()
            if words:
                commands.append(words)
                words = []
        else:
            word = (word or "") + c
    end_word()
    if words:
        commands.append(words)
    return commands


def strip_wrappers(words):
    """`words` without leading VAR=value words and wrapper commands (env, time, xargs, …) with their options."""
    words = list(words)
    while words:
        if VAR_RE.match(words[0]):
            words.pop(0)
        elif os.path.basename(words[0]) in WRAPPERS:
            name = os.path.basename(words.pop(0))
            while words and (words[0].startswith("-") or VAR_RE.match(words[0])
                             or (name in ("nice", "timeout") and re.match(r"^\d+[smhd]?$", words[0]))):
                words.pop(0)
        else:
            break
    return words


def resolve_dir(cwd, target):
    """`target` taken from `cwd`; None when it cannot be known without running the shell."""
    if re.search(r"[$`]", target) or target == "-":
        return None
    target = os.path.expanduser(target)
    if target.startswith("~"):
        return None
    if os.path.isabs(target):
        return os.path.normpath(target)
    return os.path.normpath(os.path.join(cwd, target)) if cwd else None


def merge_args(args):
    """(options, sources) of the words after `git merge`: option values (`-m <msg>`) are neither."""
    options, sources, i = [], [], 0
    while i < len(args):
        a = args[i]
        if a == "--":
            sources += args[i + 1:]
            break
        if a.startswith("-") and len(a) > 1:
            options.append(a)
            i += 2 if a in MERGE_OPTS_WITH_VALUE else 1
        else:
            sources.append(a)
            i += 1
    return options, sources


def is_local_branch(directory, name):
    return _tasklib().git(directory, "show-ref", "--verify", "-q", "refs/heads/" + name).returncode == 0


def switch_target(sub, args, directory):
    """The branch a `git switch|checkout <args>` moves `directory` to (a name, DETACHED or UNKNOWN), or None when it
    does not switch (for `checkout`: a file restore, or a name that is no local branch)."""
    if sub == "checkout" and "--" in args:
        return None
    args = args[:args.index("--")] if "--" in args else args
    if "--detach" in args or "-d" in args:
        return DETACHED
    for k, a in enumerate(args):
        if a in SWITCH_CREATE_OPTS and k + 1 < len(args):
            return args[k + 1]
    if "-" in args:
        return UNKNOWN
    names = [a for a in args if not a.startswith("-")]
    if sub == "checkout" and len(names) != 1:
        return None
    if not names:
        return None
    name = names[0]
    if re.search(r"[$`]", name):
        return UNKNOWN
    return name if sub == "switch" or is_local_branch(directory, name) else None


def git_subcommand(words, cwd):
    """(directory, subcommand, arguments) of a `git …` word list, or None without a subcommand. Global options are
    skipped; `-C <dir>` moves the directory (None when it cannot be resolved)."""
    here, i = cwd, 1
    while i < len(words) and words[i].startswith("-"):
        opt = words[i]
        if opt == "-C" and i + 1 < len(words):
            here = resolve_dir(here, words[i + 1])
        i += 2 if opt in GIT_OPTS_WITH_VALUE else 1
    return (here, words[i], words[i + 1:]) if i < len(words) else None


def scan_git(words, state, calls):
    parsed = git_subcommand(words, state["cwd"])
    if not parsed:
        return
    here, sub, args = parsed
    if sub == "merge":
        options, sources = merge_args(args)
        if not MERGE_NON_MERGING & set(options):
            calls.append(MergeCall(here, state["switched"].get(here), tuple(sources)))
    elif sub in ("switch", "checkout") and here:
        target = switch_target(sub, args, here)
        if target:
            state["switched"][here] = target


def scan(command, state, calls, depth=0):
    for words in split_commands(command):
        words = strip_wrappers(words)
        if not words:
            continue
        prog = os.path.basename(words[0])
        if prog == "cd":
            target = next((w for w in words[1:] if not w.startswith("-") or w == "-"), "~")
            state["cwd"] = resolve_dir(state["cwd"], target)
        elif prog == "git":
            scan_git(words, state, calls)
        elif depth < 3 and prog == "eval":
            scan(" ".join(words[1:]), state, calls, depth + 1)
        elif depth < 3 and prog in SHELLS:
            for k, w in enumerate(words[1:-1], 1):
                if re.match(r"^-[a-z]*c[a-z]*$", w):
                    scan(words[k + 1], state, calls, depth + 1)
                    break


def git_merge_calls(command, cwd):
    """Every `git merge` in a shell command, in order, as MergeCall(directory, branch switched to earlier in the
    command or None, merge sources). Quotes are honoured; a `git merge` inside `bash -c`/`sh -c`/`eval` strings is
    found, one inside `$( )` in double quotes is not."""
    calls = []
    scan(command, {"cwd": cwd, "switched": {}}, calls)
    return calls


def current_branch(directory):
    """The checked-out branch of the repository at `directory`, or None (no repository, detached HEAD)."""
    r = _tasklib().git(directory, "symbolic-ref", "--short", "-q", "HEAD", text=True)
    return r.stdout.strip() or None if r.returncode == 0 else None


# What a merge is judged with, per judging root: its config, {branch: merged entries} and the way-forward text.
MergeJudge = namedtuple("MergeJudge", "config by_branch way_forward")


def check_merge(event):
    """[Reason] of a shell command, one judgement per `git merge` in it."""
    command = event.tool_input.get("command") if isinstance(event.tool_input, dict) else None
    if not isinstance(command, str) or not MERGE_HINT_RE.search(command):
        return []
    reasons = []
    merge_judges = {}  # root -> MergeJudge, parsed once per hook call and only when needed
    for call in dict.fromkeys(git_merge_calls(command, event.cwd)):
        if call.directory is None:
            reasons.append(Reason(event.root, "`git merge` in a directory the guard cannot work out (a `cd` or "
                                  "`git -C` to a variable, `cd -`, …). Rule: a merge is judged on the branch of its "
                                  f"directory. {UNRESOLVED_WAY_FORWARD}"))
            continue
        judge = judging_root(event.root, call.directory, event.session)
        if judge is STEP_ASIDE:
            continue
        branch = call.switched or current_branch(call.directory)
        if branch == UNKNOWN:
            reasons.append(Reason(judge, "`git merge` after a `git switch`/`git checkout` to a branch the guard "
                                  "cannot work out (`-`, a variable, …). Rule: a merge is judged on the branch it "
                                  f"runs on. {UNRESOLVED_WAY_FORWARD}"))
            continue
        targets = [(branch, "into")] if branch and branch != DETACHED else []
        targets += [(s.removeprefix("origin/"), "from") for s in call.sources]
        if judge not in merge_judges:
            config = config_of(judge)
            merge_judges[judge] = MergeJudge(config, _tasklib().merged_map(config),
                                             MERGE_WAY_FORWARD.format(who=wording(judge).who))
        mj = merge_judges[judge]
        for name, direction in targets:
            for path, entry in mj.by_branch.get(name, []):
                what = (f"so `git merge` on {name} is refused" if direction == "into"
                        else f"so merging {name} is refused")
                reasons.append(Reason(judge, f"{entry.id} ({os.path.relpath(path, mj.config.root)}): merged into "
                                      f"{name} but not reviewed, {what}. Rule: every merge into a branch is reviewed "
                                      f"before the next one. {mj.way_forward}"))
    return list(dict.fromkeys(reasons))


SPAWN_TOOLS = ("Agent", "Workflow", "spawn_agent")
CHECKS = {tool: [check_spawn] for tool in SPAWN_TOOLS}
CHECKS["Bash"] = [check_merge]


def refusal(root, reasons):
    """The deny text of [Reason]: each repository's reasons under its guard's label (its name), the
    guard's own repository first."""
    by_root = {root: []}
    for at, reason in reasons:
        by_root.setdefault(at, []).append(reason)
    return "\n".join(f"{wording(at).label}:\n" + "\n".join(rs) for at, rs in by_root.items() if rs)


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def parse_args(argv):
    """(root, tool, ignored): the `--root` value or None (then the nearest folder above this script with a
    `tracker.toml`), the `--tool` value or None (then inferred, see session_tool), and the arguments left out. A bad
    argument never stops the guard (an exit code would block every tool call): an unknown option, a stray word, an
    option without a value or an unknown `--tool` is left out."""
    argv = sys.argv[1:] if argv is None else argv
    values, ignored, i = {"--root": None, "--tool": None}, [], 0
    while i < len(argv):
        if argv[i] in values and i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            values[argv[i]] = argv[i + 1]
            i += 2
        else:
            ignored.append(argv[i])
            i += 1
    tool = values["--tool"]
    if tool not in (None, CLAUDE, CODEX):
        ignored += ["--tool", tool]
        tool = None
    return values["--root"], tool, ignored


def fail(root, error, shell_command_ok, hint):
    """A broken guard: deny, unless it is a shell command that is no recognised merge (then it passes and says so)."""
    w = wording(root)
    if shell_command_ok and not hint:
        print(f"{w.label}: internal error, command passed: {error}", file=sys.stderr)
        return
    deny(f"{w.label} internal error: {error}. Report this to {w.who}; do not work around the guard.")


def main(argv=None):
    root, tool_arg, ignored = parse_args(argv)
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
        fail(root, f"unreadable input ({e})", shell, MERGE_HINT_RE.search(raw))
        return 0
    tool = data.get("tool_name") or ""
    checks = CHECKS.get(tool)
    if not checks:
        return 0
    try:
        event = Event(tool, data.get("tool_input"), data.get("cwd") or os.getcwd(), root,
                      session_of(session_tool(data, tool_arg)))
        reasons = [r for check in checks for r in check(event)]
        if reasons:
            deny(refusal(root, reasons))
    except Exception as e:  # noqa: BLE001 — a broken guard must be noticed, not let everything through
        hint = tool == "Bash" and MERGE_HINT_RE.search(json.dumps(data.get("tool_input")))
        fail(root, f"{type(e).__name__}: {e}", tool == "Bash", hint)
    return 0


if __name__ == "__main__":
    sys.exit(main())
