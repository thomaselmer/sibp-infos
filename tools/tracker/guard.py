#!/usr/bin/env python3
"""PreToolUse guard for Claude Code and Codex: refuses steps that skip the workflow.

Reads the hook JSON on stdin and prints the deny JSON (`hookSpecificOutput.permissionDecision: "deny"`) or nothing.
Both tools send `tool_name`, `tool_input` and `cwd` and accept the same deny JSON; they differ in the tool names
(Claude Code: Agent, Workflow; Codex: spawn_agent, alias Agent), so one script serves both.
Limit (W-91): Codex (app-server 0.175.0-0.177.0) sends a spawn as `collaborationspawn_agent` with `tool_input.message`
encrypted, so the spawn check cannot read a `Ticket:` line there and protects Claude Code sessions only.
A broken guard is noticed, not silent: an internal error or unreadable input is reported as a deny, except on the
shell tool outside a recognised merge and on a file tool, where the call passes and the problem goes to stderr (the
guard stays repairable and never blocks every edit).
Usage: guard.py [--root <repository>] [--tool claude|codex] < hook.json
A bad argument is left out with a note on stderr, never an exit code (that would block every tool call).
The installers write `--tool` with the tool whose settings file holds the hook; without it (an older install) the
session's tool is inferred from the hook input (session_tool).
The repository (task files, ID prefixes, deciders, its name in messages) is described by `tracker.toml` at its root:
`--root`, or else the nearest folder above this script that holds one.
Cheap start: a shell command that mentions no `git ... merge`, no `.md` file and (in it or its cwd) no `-tracker`
exits before subprocess or tasklib is imported.

Checks run per tool name (CHECKS); each takes the Event and returns a deny reason or None:
    spawn check   Agent / Workflow / spawn_agent: every `Ticket: [<project>] <letters>-<n>` line found in any
                  string of tool_input (any prefix; an ID the repository does not use has no entry) must name an entry
                  that is `ready` or later with a grilled-or-later spec (or a confirmed diagnosis, W-104) and whose
                  `Blocked by` tickets are finished (done, `reviewed` or `accepted`: tasklib.blocker_finished), or
                  that carries a decider's override. Every worktree of a repository has its own copy of the task
                  file (W-106): when the copy judged first refuses, the copies of the repository's other worktrees
                  (tasklib.worktree_configs, no git run) are read too and the furthest state counts, since a status
                  only moves forward: an override in any copy, or any copy's entry that passes (its spec read in its
                  own worktree) with a blocker finished or in the Done history of any copy. The refusal names the
                  other copies that hold the ticket. A status a decider sets back, or an override a decider takes
                  back, must be changed in every worktree.
                  Tracker folder (W-107): a repository with a worktree on branch `tracker` keeps its one ticket state
                  there (found from the git folders' HEAD files, no git run: tasklib.tracker_config); spawn and merge
                  checks read only its task files and Done histories, no copies; ticket docs and specs are still read
                  in the checkout whose config judges.
    merge check   Bash (Claude Code and Codex, `tool_input.command`): a command running `git merge` (also behind
                  env/time/command/xargs, in groups, `bash -c`, by full path) is refused while any ticket in any
                  TASKS.md is `merged` on the branch it merges into or on a branch it merges in, and not yet
                  `reviewed`. The branch is that of the merge's working directory (cwd of the hook, moved by
                  `cd <dir>` and `git -C <dir>`; changed by `git switch|checkout <branch>` earlier in the command).
                  A directory or branch the guard cannot work out is refused.
                  Coverage, per ticket: every non-merge commit a source brings in (`<target>..<source>`) whose
                  subject names a ticket (`T-177: …`, `<project> T-177: …`, resolved like a `Ticket:` line in the
                  merge's directory) with a `reviewed`/`accepted` marker naming a commit must be that commit or an
                  ancestor of it; the commits beyond it are named in the refusal with the ticket. Commits naming no
                  ticket, or a ticket without such a marker or with a marker commit unknown to the repository, pass;
                  so does a ticket whose project another repository's guard judges (step aside: no lookup here) and a
                  ticket found twice none of whose entries has such a marker.
                  A `git merge` without a source is judged on the upstream of its branch (none: nothing to check); a
                  branch created earlier in the command from the commit it starts from. A target the guard cannot work
                  out, a ticket found twice with such a marker and a failing git call refuse the merge. Known gap: the
                  guard runs before the command, so `git fetch … && git merge origin/x` is judged on `origin/x` as it
                  was before the fetch. Git starts only for a `git merge`: `git symbolic-ref` for its branch, and only
                  when some marker of a repository the subjects can be looked up in names a commit, `git rev-parse`
                  for the upstream of a merge without a source, one `git cat-file --batch-check` for the target, the
                  sources and every marker commit, one `git log` per source, one `git rev-list` per ticket with
                  commits beyond its marker commit. No override.
    task-file     Bash (`tool_input.command`): a command that writes a task file or its Done history (base names from
    check         the config, plus `TASKS_Done.md`; matched by base name, wherever the path) is refused; the forms and
                  known gaps: `writes_task_file`. Reading, staging and `git restore --staged` pass. Judged with the
                  guard's own config only (T-173 retro: script rewrites emptied task files another session had work
                  in). The refusal names `task.py close` and `task.py stage` as the way forward (W-87).
    tracker       Bash, and Claude Code's Edit / Write / NotebookEdit (FILE_TOOLS): a write to any file in a tracker
    writes        folder (tasklib.tracker_folder_of: the checkout on branch `tracker` of a repository with a
                  `tracker.toml`; any repository, judged by the path) is refused, since agents change ticket state only
                  through `task.py` (W-113). Shell writes are found as for task files (shell_write), plus `git reset
                  --hard`, `git clean` and a discarding `git checkout|restore|stash` run in the folder (they throw
                  away Andreas's uncommitted hand edits); they need `-tracker` in the command or its cwd (the folder
                  is `<checkout>-tracker`); this refusal comes before the task-file one. Andreas's own edits never
                  pass through the guard. Codex's file-edit tool is not matched (its hook tool name is not known
                  here): in Codex only shell writes are refused.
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
import functools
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
    return (f"Way forward: report this to {w.who}. The ticket needs [status: ready] or later, a spec grilled or "
            f"later (its spec entry's [spec: …] marker, else its header status) and its blockers done, reviewed or "
            f"accepted, or {w.who} writes [override: {w.marker_name} <date> \"<their words>\"] into the entry. Agents "
            f"never write an override themselves.")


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


_TASKS_CONFIGS = {}


def tasks_config(root):
    """The config whose task files hold the ticket state of `root`'s repository: moved into its tracker folder when
    it has a worktree on branch `tracker` (tasklib.tracker_config, W-107; read without git), else that of `root`.
    Once per hook call."""
    if root not in _TASKS_CONFIGS:
        _TASKS_CONFIGS[root] = _tasklib().tracker_config(config_of(root))
    return _TASKS_CONFIGS[root]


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


Reason = namedtuple("Reason", "root text")  # a deny reason and the repository root whose config judged it
# One ticket to look up: in the task files of `root`, in `project` (None: every project) or, with `of_cwd`, in the
# project of the directory the TicketFinder works for, under that root's config.
Lookup = namedtuple("Lookup", "root tid project of_cwd")


def ticket_lookups(root, judge, tickets, session):
    """[Lookup] of `tickets` [(named project or None, ID)] seen in a directory judged with `judge` (judging_root, not
    STEP_ASIDE; `root` as in Event.root): without a project, in the project of the directory under `judge`'s config;
    with one, under `judge` when the directory lies in another repository, else under the root that judges the
    project's source repository (project_judging_root; left out when another guard judges there)."""
    lookups = []
    for named, tid in tickets:
        if named is None:
            lookups.append(Lookup(judge, tid, None, True))
        elif judge != root:  # the directory is another repository's checkout: the project is looked up there
            lookups.append(Lookup(judge, tid, named, False))
        else:
            other = project_judging_root(config_of(judge), root, named, session)
            if other is not STEP_ASIDE:
                lookups.append(Lookup(other, tid, named, False))
    return lookups


class TicketFinder:
    """Finds the entries of Lookups made in the directory `cwd`: its project worked out once per root, each task file
    parsed once (`parsed`: path -> TasksFile, may be shared with tasklib.merge_markers)."""

    def __init__(self, cwd, parsed=None):
        self.cwd = cwd
        self.parsed = {} if parsed is None else parsed
        self._cwd_projects = {}

    def project(self, lookup):
        """The project `lookup` is searched in (None: every project)."""
        if not lookup.of_cwd:
            return lookup.project
        if lookup.root not in self._cwd_projects:
            self._cwd_projects[lookup.root] = project_of_cwd(config_of(lookup.root), self.cwd)
        return self._cwd_projects[lookup.root]

    def find(self, lookup, config=None):
        """(TasksFile, Entry) of `lookup`, or None. Raises tasklib.AmbiguousEntry. `config`: the config of another
        worktree's copy (tasklib.worktree_configs) instead of that of `lookup.root` (tasks_config)."""
        return _tasklib().find_entry(config or tasks_config(lookup.root), lookup.tid, self.project(lookup),
                                     self.parsed)

    def find_copy(self, lookup, config):
        """(TasksFile, Entry) of `lookup` in the worktree copy under `config`, or None (no entry, or ambiguous)."""
        try:
            return self.find(lookup, config)
        except _tasklib().AmbiguousEntry:
            return None

    def copies(self, tf, configs):
        """The TasksFiles of `tf`'s file under each of `configs` (one per checkout) that exist, `tf` left out."""
        rel = os.path.relpath(tf.path, tf.config.root)
        found = (_tasklib().parsed_tasks(os.path.join(c.root, rel), c, self.parsed) for c in configs)
        return [copy for copy in found
                if copy is not None and os.path.realpath(copy.path) != os.path.realpath(tf.path)]


def judge_ticket(finder, lookup):
    """Deny reason for spawning an implementer for the ticket of `lookup`, or None when it may start. With a project
    (named in the line or of the working directory) only that project is searched; with none, every project is.
    Every worktree of the repository has its own copy of the task file (W-106): when the copy under `lookup.root`
    does not let the ticket start, the copies of the other worktrees are read too and the furthest state counts
    (a status only moves forward): an override in any copy, or any copy's entry that passes (its spec read in its own
    worktree), with a blocker finished in any copy. Refused: the reason of the copy with the furthest status.
    A repository with a tracker folder (W-107) has one state: only its task files are read, no copies."""
    found = finder.find(lookup)  # raises AmbiguousEntry
    reason = entry_reason(finder, lookup, found, ())
    if reason is None or tasks_config(lookup.root).in_tracker:
        return reason
    configs = _tasklib().worktree_configs(config_of(lookup.root))
    if not configs:
        return reason
    copies = [c for c in (finder.find_copy(lookup, config) for config in configs) if c is not None]
    candidates = ([found] if found else []) + copies
    if any(entry.override for _, entry in candidates):
        return None
    every = [config_of(lookup.root)] + configs
    first_reason = None
    for candidate in sorted(candidates, key=lambda c: status_rank_of(c[1]), reverse=True):  # stable: own copy first
        candidate_reason = entry_reason(finder, lookup, candidate, every)
        if candidate_reason is None:
            return None
        first_reason = first_reason or candidate_reason
    held = ", ".join(tf.config.root for tf, _ in copies)
    also = (f"Also read the copies in {held}." if held
            else f"No other worktree's copy holds {lookup.tid}: {', '.join(c.root for c in configs)}.")
    return f"{first_reason or reason} {also}"


def status_rank_of(entry):
    """The rank of an entry's status for comparing copies; tasklib.NO_RANK without a status marker."""
    tasklib = _tasklib()
    return tasklib.NO_RANK if entry.status is None else tasklib.status_rank(entry.status.word)


def entry_reason(finder, lookup, found, configs):
    """Deny reason for the entry `found` ((TasksFile, Entry) or None), or None when it may start; `configs`: the
    configs of the checkouts whose copies of the task file count for its blockers (W-106; empty: only its own)."""
    root, tid = lookup.root, lookup.tid
    tasklib = _tasklib()
    config = config_of(root)
    if found is None:
        return (f"{tid}: no entry in {searched(config, tid, finder.project(lookup))}. Rule: a spawned implementer "
                f"needs a ticket entry. {way_forward(root)}")
    tf, entry = found
    if entry.override:
        return None
    where = tf.config.shown(tf.path)
    rule = ("Rule: an implementer is spawned only for a ticket that is ready or later with a grilled spec, whose "
            "blockers are done, reviewed or accepted.")

    def refuse(msg):
        return f"{tid} ({where}): {msg}. {rule} {way_forward(root)}"

    if entry.status is None:
        return refuse("no status marker (plain task)")
    if tasklib.status_rank(entry.status.word) < tasklib.status_rank("ready"):
        return refuse(f"status '{entry.status.word}', not ready")
    gate = tasklib.spec_gate(tf, entry)
    if gate:
        return refuse(gate.reason)
    others = finder.copies(tf, configs)
    blockers = tasklib.unfinished_blockers(tf, entry, copies=others)
    return refuse("; ".join(blockers)) if blockers else None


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
    tasklib = _tasklib()
    finder = TicketFinder(event.cwd)
    reasons = []
    for lookup in ticket_lookups(event.root, judge, tickets, event.session):
        try:
            reason = judge_ticket(finder, lookup)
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
                     "ticket to {shape}), then merge. Report this to {who}; "
                     "agents never mark a ticket reviewed without the review.")
COVERAGE_WAY_FORWARD = ("Way forward: review the commits no review covered (`/code-review`), then set each ticket's "
                        "marker to the reviewed commit and date ({shape}); an accepted ticket is accepted again by "
                        "{who}. Then merge. Report this to {who}; there is no override for merges.")
UNRESOLVED_WAY_FORWARD = ("Way forward: run the merge from the repository directory itself (start the command "
                          "there, `cd` to a literal path, no variables or `cd -`).")
GIT_FAILED_WAY_FORWARD = "Way forward: report this to {who}; do not work around the guard."
# A `git switch|checkout` earlier in the command: the branch it moves to (a name, DETACHED or UNKNOWN) and, for a branch
# it creates, the revision that branch starts from (UNKNOWN when it cannot be known); None for an existing branch.
Switch = namedtuple("Switch", "branch start")
MergeCall = namedtuple("MergeCall", "directory switched sources")  # directory None: cannot be resolved


def split_commands(command):
    """A shell command as a list of simple commands, each a list of unquoted words (rules: `shell_segments`)."""
    return [words for words, _ in shell_segments(command)]


def closing_paren(command, at):
    """The index of the `)` matching the `(` at `at` (quotes skipped), or len(command) when it is missing."""
    depth, quote = 0, None
    for j in range(at, len(command)):
        c = command[j]
        if quote:
            quote = None if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return j
    return len(command)


def shell_segments(command, keep_redirects=False):
    """The simple commands of a shell command as (unquoted words, redirects). Splits on ; & | newline and parentheses
    outside quotes; an unbalanced quote runs to the end (the merge is still seen; Bash refuses such a command, so it
    writes nothing). Without `keep_redirects` redirects stay plain word characters and the list is empty. With it,
    each unquoted `>`, `>>`, `>|`, `>&`, `&>`, `&>>` or `<` (with a leading fd number) and its target word go into
    redirects as (operator, target), wherever they stand in a word; a `$(…)`, `<(…)` or `>(…)` stays in its word as
    `$()`, `<()`, `>()` and its body is split into simple commands of its own."""
    segments, words, redirects, word, quote, i, pending = [], [], [], None, None, 0, None
    n = len(command)

    def end_word():
        nonlocal word, pending
        if word is not None:
            if pending:
                redirects.append((pending, word))
                pending = None
            else:
                words.append(word)
            word = None

    def end_segment():
        nonlocal words, redirects, pending
        end_word()
        if words or redirects:
            segments.append((words, redirects))
        words, redirects, pending = [], [], None

    while i < n:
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
        elif keep_redirects and c in "$<>" and command[i:i + 1] == "(":
            close = closing_paren(command, i)
            segments.extend(shell_segments(command[i + 1:close], keep_redirects))
            word = (word or "") + c + "()"
            i = close + 1
        elif keep_redirects and (c in "<>" or (c == "&" and command[i:i + 1] == ">")):
            fd = word if word is not None and word.isdigit() else ""
            if fd:
                word = None
            else:
                end_word()
            op = c
            if c == "&":
                op, i = op + ">", i + 1
            if c == "<":
                while command[i:i + 1] == "<":
                    op, i = op + "<", i + 1
            elif command[i:i + 1] == ">" or (op == ">" and command[i:i + 1] in ("|", "&")):
                op, i = op + command[i], i + 1
            pending = fd + op
        elif c in ";&|\n()":
            end_segment()
        else:
            word = (word or "") + c
    end_segment()
    return segments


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


def unresolvable(word):
    """True when `word` (a directory, branch or revision) cannot be known without running the shell: `-` (the previous
    one) or a word with a variable or command substitution."""
    return word == "-" or re.search(r"[$`]", word) is not None


def resolve_dir(cwd, target):
    """`target` taken from `cwd`; None when it cannot be known without running the shell."""
    if unresolvable(target):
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


def created_start(option, positional, previous):
    """The revision a branch created by `option` (-c, -b, --orphan, …) starts from: the start-point argument (first of
    `positional`), else the commit the `previous` Switch of the command left HEAD at, else "HEAD"; UNKNOWN for
    `--orphan` (no commit) and for what cannot be known without running the shell."""
    if option == "--orphan":
        return UNKNOWN
    if positional:
        return UNKNOWN if unresolvable(positional[0]) else positional[0]
    if previous is None:
        return "HEAD"
    at = previous.start or previous.branch
    return UNKNOWN if at in (DETACHED, UNKNOWN) else at


def switch_target(sub, args, directory, previous=None):
    """The Switch of a `git switch|checkout <args>` in `directory` (`previous`: the Switch of the same directory earlier
    in the command, or None), or None when it does not switch (for `checkout`: a file restore, or a name that is no
    local branch)."""
    if sub == "checkout" and "--" in args:
        return None
    args = args[:args.index("--")] if "--" in args else args
    if "--detach" in args or "-d" in args:
        return Switch(DETACHED, None)
    for k, a in enumerate(args):
        if a in SWITCH_CREATE_OPTS and k + 1 < len(args):
            positional = [w for i, w in enumerate(args) if i not in (k, k + 1) and (w == "-" or not w.startswith("-"))]
            return Switch(args[k + 1], created_start(a, positional, previous))
    names = [a for a in args if a == "-" or not a.startswith("-")]
    if not names or (sub == "checkout" and len(names) != 1):
        return None
    name = names[0]
    if unresolvable(name):
        return Switch(UNKNOWN, None)
    return Switch(name, None) if sub == "switch" or is_local_branch(directory, name) else None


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
        target = switch_target(sub, args, here, state["switched"].get(here))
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
    """Every `git merge` in a shell command, in order, as MergeCall(directory, Switch earlier in the command or None,
    merge sources). Quotes are honoured; a `git merge` inside `bash -c`/`sh -c`/`eval` strings is
    found, one inside `$( )` in double quotes is not."""
    calls = []
    scan(command, {"cwd": cwd, "switched": {}}, calls)
    return calls


def current_branch(directory):
    """The checked-out branch of the repository at `directory`, or None (no repository, detached HEAD)."""
    r = _tasklib().git(directory, "symbolic-ref", "--short", "-q", "HEAD", text=True)
    return r.stdout.strip() or None if r.returncode == 0 else None


# What a merge is judged with, per judging root: its config, {branch: merged entries}, the entries whose
# `reviewed`/`accepted` marker names a commit, the deciders (`who`) of its refusals, and the task files parsed so far
# (path -> TasksFile, one dict for every root of a hook call, shared with the ticket lookups of the coverage check).
MergeJudge = namedtuple("MergeJudge", "config by_branch covering who parsed")
# `<ID>:` or `<project> <ID>:` at the start of a commit subject (`T-177: …`, `finance-app T-177: …`, `workspace W-82:
# …`): the ticket the commit belongs to, resolved like a `Ticket:` line.
SUBJECT_TICKET_RE = re.compile(r"^(?:(?P<project>[A-Za-z0-9][\w.-]*)[ \t]+)?(?P<id>[A-Za-z]+-\d+):")
# A ticket whose marker names a commit and the commits [(full hash, `<hash> <subject>`)] of a merge that name it.
TicketCommits = namedtuple("TicketCommits", "tasks_file entry commits")
# A ticket and its commits [`<hash> <subject>`] that are neither its marker commit nor an ancestor of it.
Uncovered = namedtuple("Uncovered", "tasks_file entry lines")

UNCOVERED_SHOWN = 10  # uncovered commits named per ticket in a refusal; the rest are counted


def resolve_commits(directory, revisions):
    """{revision: full commit hash} of the revisions that name a commit in the repository at `directory`, from one
    `git cat-file --batch-check`; {} outside a repository."""
    revisions = list(dict.fromkeys(r for r in revisions if r and "\n" not in r and "\0" not in r))
    if not revisions:
        return {}
    r = _tasklib().git(directory, "cat-file", "--batch-check=%(objectname) %(objecttype)", text=True,
                       input="".join(f"{rev}^{{commit}}\n" for rev in revisions))
    if r.returncode != 0:
        return {}
    found = {}
    for rev, line in zip(revisions, r.stdout.splitlines()):
        sha, _, kind = line.partition(" ")
        if kind == "commit":
            found[rev] = sha
    return found


def coverage_target(switched, branch):
    """The revision a merge on `branch` merges into, for the coverage check: after a `git switch|checkout` earlier in
    the command (`switched`), the commit a branch it created starts from, or its branch (UNKNOWN after `--detach`);
    else `branch`, or HEAD on a detached HEAD."""
    if switched is None:
        return branch or "HEAD"
    if switched.start:
        return switched.start
    return UNKNOWN if switched.branch == DETACHED else switched.branch


def uncovered_refusal(mj, source, into, uncovered):
    """The refusal text of a merge of `source` into `into` that brings in commits of tickets beyond their marker
    commits (`uncovered`: [Uncovered]); the way forward names the marker shape of each ticket's own word."""
    parts, shapes = [], []
    for u in uncovered:
        e = u.entry
        shown = "; ".join(f"`{line}`" for line in u.lines[:UNCOVERED_SHOWN])
        more = f" and {len(u.lines) - UNCOVERED_SHOWN} more" if len(u.lines) > UNCOVERED_SHOWN else ""
        parts.append(f"{e.id} ({u.tasks_file.config.shown(u.tasks_file.path)}, {e.status.word} at "
                     f"{e.status.commit}): "
                     f"{shown}{more}")
        shapes.append(f"{e.id}: {_tasklib().rules(u.tasks_file.config).shapes[e.status.word]}")
    count = sum(len(u.lines) for u in uncovered)
    return (f"merging {source} into {into} brings in {count} commit(s) of reviewed or accepted tickets that their "
            f"review did not cover: {' | '.join(parts)}. Rule: every commit that names a ticket with a reviewed or "
            "accepted marker is the marker's commit or an ancestor of it. "
            + COVERAGE_WAY_FORWARD.format(who=mj.who, shape="; ".join(shapes)))


def git_failed_refusal(mj, directory, call, result, source):
    return (f"`git {call}` failed in {directory} ({result.stderr.strip() or f'exit {result.returncode}'}), so the "
            f"guard cannot tell which commits merging {source} brings in. Rule: a merge whose review coverage cannot "
            f"be checked is refused. {GIT_FAILED_WAY_FORWARD.format(who=mj.who)}")


AMBIGUOUS_SUBJECT = ("`{shown}` names {tid}, which is ambiguous: {where}. Rule: a commit that names a ticket is "
                     "judged against that ticket's marker. Way forward: merge from the project's directory, or report "
                     "this to {who}.")
UNRESOLVED_TARGET = ("`git merge` into a commit the guard cannot work out (after `git switch --detach`, `--orphan`, "
                     "a start point `-` or a variable, on a branch without commits, …) while a reviewed or accepted "
                     "ticket's commit is known to the repository. Rule: a merge is judged against the commit it "
                     "merges into. Way forward: switch to or create the branch in a command of its own, then merge.")


def merge_sources(directory, call, into):
    """(sources, {source: full hash} already known) of a merge: its sources, or else the upstream of `into` (none, or
    a detached HEAD: no sources)."""
    if call.sources:
        return list(dict.fromkeys(call.sources)), {}
    upstream = f"{into}@{{upstream}}" if into else None
    r = _tasklib().git(directory, "rev-parse", "--verify", "-q", upstream, text=True) if upstream else None
    if r is None or r.returncode != 0:
        return [], {}
    return [upstream], {upstream: r.stdout.strip()}


def covering_roots(event, judge):
    """The roots whose task files the commit subjects of a merge judged with `judge` can be looked up in (as
    ticket_lookups does): `judge`, and when it is the guard's own root, the root that judges each project of its
    `local_paths` table (none where another guard steps in). Reads the file system only: no git."""
    roots = [judge]
    if judge == event.root:
        config = config_of(judge)
        for name in dict.fromkeys(name for name, _ in local_path_rows(config)):
            other = project_judging_root(config, event.root, name, event.session)
            if other is not STEP_ASIDE and other not in roots:
                roots.append(other)
    return roots


def coverage_reasons(event, judge, merge_judge, call, branch):
    """[Reason] of the `git merge` `call` on `branch` (DETACHED on a detached HEAD), judged with `judge`
    (`merge_judge(root)`: the MergeJudge of a root): every non-merge commit a source brings in (`<target>..<source>`)
    whose subject names a ticket (SUBJECT_TICKET_RE, resolved like a `Ticket:` line in the merge's directory) with a
    `reviewed`/`accepted` marker naming a commit must be that commit or an ancestor of it. Commits naming no ticket, a
    ticket without such a marker or with a marker commit unknown to the repository, a ticket found twice none of
    whose entries has such a marker, and a ticket another repository's guard judges (no lookup) pass. No sources: the
    upstream of the branch (none: nothing to check). A target that names no commit, a ticket found twice with such a
    marker, or a failing git call refuses the merge. Starts git only when some marker of a root the subjects can be
    looked up in (covering_roots) names a commit: then `git rev-parse` for the upstream of a merge without a source,
    one `git cat-file --batch-check` for the target, the sources and every marker commit, one `git log` per source
    and one `git rev-list` per ticket with commits beyond its marker commit."""
    mj = merge_judge(judge)
    covering = [e for root in covering_roots(event, judge) for _, e in merge_judge(root).covering]
    if not covering:
        return []
    tasklib, directory = _tasklib(), call.directory
    into = branch if branch != DETACHED else None
    target = coverage_target(call.switched, branch)
    sources, known = merge_sources(directory, call, into)
    known.update(resolve_commits(directory, [target, *(s for s in sources if s not in known),
                                             *(e.status.commit for e in covering)]))
    sources = [s for s in sources if s in known]  # git merge refuses a source that names no commit
    if not sources or not any(e.status.commit in known for e in covering):
        return []
    if target not in known:
        return [Reason(judge, UNRESOLVED_TARGET)]
    exclude = "^" + known[target]
    finder, found, reasons = TicketFinder(directory, mj.parsed), {}, []
    for source in sources:
        r = tasklib.git(directory, "log", "--no-merges", "--format=%H %h %s", known[source], exclude, text=True)
        if r.returncode != 0:
            reasons.append(Reason(judge, git_failed_refusal(mj, directory, "log", r, source)))
            continue
        by_ticket = {}  # (tasks file path, ID) -> TicketCommits
        for line in r.stdout.splitlines():
            sha, _, shown = line.partition(" ")
            m = SUBJECT_TICKET_RE.match(shown.partition(" ")[2])
            if not m:
                continue
            key = (m.group("project"), m.group("id"))
            if key not in found:
                lookups = ticket_lookups(event.root, judge, [key], event.session)
                try:
                    found[key] = finder.find(lookups[0]) if lookups else None  # no lookup: another guard judges
                except tasklib.AmbiguousEntry as e:
                    found[key] = None
                    if any(entry.status and entry.status.commit for _, entry in e.found):
                        reasons.append(Reason(judge, AMBIGUOUS_SUBJECT.format(shown=shown, tid=e.ticket_id,
                                                                              where=e.where, who=mj.who)))
            if found[key] is None:
                continue
            tf, entry = found[key]
            if entry.status and entry.status.commit:
                by_ticket.setdefault((tf.path, entry.id), TicketCommits(tf, entry, [])).commits.append((sha, shown))
        uncovered, failed = ticket_coverage(directory, known, exclude, by_ticket.values())
        if failed is not None:
            reasons.append(Reason(judge, git_failed_refusal(mj, directory, "rev-list", failed, source)))
        elif uncovered:
            reasons.append(Reason(judge, uncovered_refusal(mj, source, into or "HEAD", uncovered)))
    return reasons


def ticket_coverage(directory, known, exclude, tickets):
    """([Uncovered], failed git result or None) of `tickets` [TicketCommits]: the commits of each ticket that are
    neither its marker commit nor an ancestor of it (`exclude`: `^<target>`). `known`: {revision: full hash} with
    every marker commit the repository knows, resolved once per merge (coverage_reasons); a marker commit missing
    there leaves its ticket out."""
    uncovered = []
    for t in tickets:
        marker = known.get(t.entry.status.commit)
        candidates = [sha for sha, _ in t.commits if sha != marker]
        if marker is None or not candidates:
            continue
        r = _tasklib().git(directory, "rev-list", *candidates, "^" + marker, exclude, text=True)
        if r.returncode != 0:
            return [], r
        beyond = set(r.stdout.split())
        lines = [line for sha, line in t.commits if sha in beyond]
        if lines:
            uncovered.append(Uncovered(t.tasks_file, t.entry, lines))
    return uncovered, None


def check_merge(event):
    """[Reason] of a shell command, one judgement per `git merge` in it."""
    command = event.tool_input.get("command") if isinstance(event.tool_input, dict) else None
    if not isinstance(command, str) or not MERGE_HINT_RE.search(command):
        return []
    reasons = []
    merge_judges, parsed = {}, {}  # root -> MergeJudge, parsed once per hook call and only when needed

    def merge_judge(root):
        if root not in merge_judges:
            config = tasks_config(root)
            markers = _tasklib().merge_markers(config, parsed)
            merge_judges[root] = MergeJudge(config, markers.merged, markers.covering, wording(root).who, parsed)
        return merge_judges[root]

    for call in dict.fromkeys(git_merge_calls(command, event.cwd)):
        if call.directory is None:
            reasons.append(Reason(event.root, "`git merge` in a directory the guard cannot work out (a `cd` or "
                                  "`git -C` to a variable, `cd -`, …). Rule: a merge is judged on the branch of its "
                                  f"directory. {UNRESOLVED_WAY_FORWARD}"))
            continue
        judge = judging_root(event.root, call.directory, event.session)
        if judge is STEP_ASIDE:
            continue
        branch = call.switched.branch if call.switched else current_branch(call.directory)
        if branch == UNKNOWN:
            reasons.append(Reason(judge, "`git merge` after a `git switch`/`git checkout` to a branch the guard "
                                  "cannot work out (`-`, a variable, …). Rule: a merge is judged on the branch it "
                                  f"runs on. {UNRESOLVED_WAY_FORWARD}"))
            continue
        targets = [(branch, "into")] if branch and branch != DETACHED else []
        targets += [(s.removeprefix("origin/"), "from") for s in call.sources]
        mj = merge_judge(judge)
        reasons += coverage_reasons(event, judge, merge_judge, call, branch)
        shape = _tasklib().rules(mj.config).shapes["reviewed"]
        for name, direction in targets:
            for path, entry in mj.by_branch.get(name, []):
                what = (f"so `git merge` on {name} is refused" if direction == "into"
                        else f"so merging {name} is refused")
                reasons.append(Reason(judge, f"{entry.id} ({mj.config.shown(path)}): merged into "
                                      f"{name} but not reviewed, {what}. Rule: every merge into a branch is reviewed "
                                      f"before the next one. "
                                      f"{MERGE_WAY_FORWARD.format(who=mj.who, shape=shape)}"))
    return list(dict.fromkeys(reasons))


# Cheap pre-check: a command naming no Markdown file, or with no write token, writes no task file.
TASK_FILE_HINT_RE = re.compile(r"\.md\b")
# Named in a command or its cwd before a tracker-folder write is looked for (the folder is `<checkout>-tracker`).
TRACKER_HINT = "-tracker"
WRITE_HINT_RE = re.compile(r">|\btee\b|\s-\w*i|--in-place|\b(?:cp|mv|rm|install|truncate|dd|git)\b|open\(|"
                           r"write_text\(|writeFileSync\(")
HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)(\w+)\1")
IN_PLACE_FLAG_RE = re.compile(r"^(?:-\w*i|--in-place)")
# `open(<path>, "w")`, the path may hold one level of calls (`os.path.join(a, b)`)
SCRIPT_WRITE_RE = re.compile(r"""open\((?:[^()]|\([^()]*\))*?,\s*['"](?:[wax]|r\+)|\.write_text\(|writeFileSync\(""")
REPLACES_OR_REMOVES = {"cp", "mv", "truncate", "install", "rm"}
DISCARDING_GIT = {"checkout", "restore", "stash"}  # git subcommands that reset a named file's uncommitted lines
TASK_FILE_WAY_FORWARD = ("Rule: change a task file with small exact edits of the file-edit tool, re-read just before; "
                         "other sessions may hold uncommitted work in it, and a shell or script write loses it. "
                         "Way forward: make the change with the edit tool; to close a task (done line, keep-10 move) "
                         "run `{task} close <id> \"<outcome>\"`; to stage only your own entries run "
                         "`{task} stage <id>...` (W-87).")
TASK_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "task.py")


def task_file_names(root):
    """Base names of the repository's task files and their Done history (`TASKS.md`, `TASKS_Done.md`, …)."""
    config = config_of(root)
    return frozenset({os.path.basename(row.pattern) for row in config.task_files} | {_tasklib().DONE_HISTORY})


@functools.lru_cache(maxsize=None)
def task_file_patterns(names):
    """(any mention, a word ending in one of `names`) for the task file base names `names`."""
    name_re = "|".join(re.escape(n) for n in sorted(names))
    return re.compile(rf"(?<![\w.-])(?:{name_re})\b"), re.compile(rf"(?:^|/|=)(?:{name_re})$")


def split_heredocs(command):
    """(the command with heredoc bodies taken out, [each body's text] in order): a body is data, not shell."""
    shell, bodies, lines = [], [], iter(command.split("\n"))
    for line in lines:
        shell.append(line)
        for _, tag in HEREDOC_RE.findall(line):
            body = []
            for text in lines:
                if text.strip() == tag:
                    break
                body.append(text)
            bodies.append("\n".join(body))
    return "\n".join(shell), bodies


INTERPRETERS_RE = re.compile(r"^(?:python3?(?:\.\d+)?|node|ruby|perl)$")
STRING_LITERAL_RE = re.compile(r"""(['"])((?:(?!\1)[^\\\n]|\\.)*)\1""")


SUBSHELL_RE = re.compile(r"(?<![$<>\w])\(")   # a `( … )` group: a `cd` in it does not move the commands after it
QUOTED_RE = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")


def in_tracker_repository(path):
    """False only when `path` is known and no folder above it holds a `tracker.toml` (a fixture in /tmp or a
    scratchpad is no task file of any repository; W-98)."""
    return path is None or _tasklib().find_up(os.path.dirname(path), "tracker.toml") is not None


def is_task_file_write(cwd, word):
    """True when a shell word written to (a redirect target, a `cp` target, …) may be a task file of a repository:
    its folder, taken from `cwd`, is unknown or below a `tracker.toml`."""
    return in_tracker_repository(resolve_dir(cwd, word))


def literal_outside(word):
    """True when a script's string literal is an absolute path whose first folder exists and that lies below no
    `tracker.toml`. Any other literal (relative, a fragment such as `/projects/p/TASKS.md` joined to a base, a
    template with `{…}`) may name a task file wherever the script joins it (review P7, P8, S3)."""
    if "{" in word or not os.path.isabs(word):
        return False
    first = word.strip("/").split("/", 1)[0]
    return os.path.isdir("/" + first) and not in_tracker_repository(os.path.normpath(word))


# What a shell write finder looks for: is_target(cwd, word) for a word the command writes to (a redirect target, a
# `cp` target, an interpreter argument), is_literal(cwd, text) for the whole text of a string literal in an inline
# script that opens a file for writing.
Targets = namedtuple("Targets", "is_target is_literal")


def task_file_targets(names):
    """Targets of the task files `names` (base names): a word ending in a name whose folder is unknown or below a
    `tracker.toml`; a literal ending in a name that `literal_outside` does not place outside every repository."""
    _, target_re = task_file_patterns(names)
    return Targets(lambda cwd, word: bool(target_re.search(word)) and is_task_file_write(cwd, word),
                   lambda cwd, text: bool(target_re.search(text)) and not literal_outside(text))


def in_tracker_folder(cwd, word):
    """True when `word`, taken from `cwd`, is a tracker folder or lies in one (tasklib.tracker_folder_of); a path that
    cannot be known (`$X`, no cwd) is not."""
    if word.startswith("-"):   # an option (`rm -f`, `tee -a`), never a path
        return False
    path = resolve_dir(cwd, word)
    return path is not None and _tasklib().tracker_folder_of(path) is not None


TRACKER_TARGETS = Targets(in_tracker_folder, in_tracker_folder)


def script_writes(script, args, cwd, targets):
    """The target an interpreter script writes, or None: the script opens a file for writing and names a target as
    an argument of the interpreter (taken from `cwd`) or as a string literal whose whole text is the path. A mention
    inside longer text is data (W-98)."""
    if not SCRIPT_WRITE_RE.search(script):
        return None
    for word in args:
        if targets.is_target(cwd, word):
            return word
    for m in STRING_LITERAL_RE.finditer(script):
        if targets.is_literal(cwd, m.group(2)):
            return m.group(2)
    return None


def cd_target(cwd, args, in_group):
    """The folder after `cd <args>`: options skipped (review S2); None (unknown) for a `cd` in a command with a `( … )`
    group, whose `cd` may move only the group (review S1), or one `resolve_dir` cannot know."""
    if in_group:
        return None
    rest = [a for a in args if not a.startswith("-") or a == "-"]
    return resolve_dir(cwd, rest[0] if rest else "~")


def writes_task_file(command, names, cwd=None):
    """The task file name a shell command writes, or None (shell_write with task_file_targets). A task file below no
    folder with a `tracker.toml` passes, one whose folder cannot be known (no `cwd`, `cd "$X"`, `cd -`) is a write.
    Known gap besides shell_write's: a name built from parts in a script (`"TASKS" + ".md"`)."""
    named_re, _ = task_file_patterns(names)
    if named_re.search(command) is None:
        return None
    word = shell_write(command, task_file_targets(names), cwd)
    return None if word is None else os.path.basename(word.split("=")[-1])


def shell_write(command, targets, cwd=None):
    """The word naming a Targets path a shell command writes, or None: a redirect or `tee` onto it, an in-place `sed`/
    `perl`/`ruby`, `cp`/`install`/`dd` onto it, `mv` of it, `truncate`/`rm`, `git checkout`/`restore`/`stash` of it
    (git_discards, `-C <dir>` respected), or an interpreter's inline script (`-c`, heredoc) that names it
    (`script_writes`) and opens a file for writing. A heredoc fed to another program is data; a `sed`/`perl`/`ruby`
    script is no path (without_script). Paths are taken from `cwd` as moved by `cd`. Known gaps: commands inside
    `bash -c`/`eval` (only their redirects are seen), a `$(…)` inside double quotes, a script file run with the path
    as argument, and programs not listed (`touch`, `ln`, `patch`, `git apply`, `awk -i inplace`)."""
    shell, bodies = split_heredocs(command)
    in_group = SUBSHELL_RE.search(QUOTED_RE.sub("", shell)) is not None
    bodies = iter(bodies)
    for words, redirects in shell_segments(shell, keep_redirects=True):
        # each `<<` takes the next heredoc body, so a body belongs to its own command (review P9)
        own_bodies = [next(bodies, "") for op, _ in redirects if op.startswith("<<")]
        for op, target in redirects:
            duplicates = op.endswith("&") and (target.isdigit() or target == "-")   # `2>&1`, `>&-`: no file
            if ">" in op and not duplicates and targets.is_target(cwd, target):
                return target
        words = strip_wrappers(words)
        if not words:
            continue
        program, args = os.path.basename(words[0]), words[1:]
        if program == "cd":
            cwd = cd_target(cwd, args, in_group)
            continue
        # the interpreter, also behind a launcher (`uv run python3 …`); perl/ruby -i are in-place edits (below)
        at = next((i for i, w in enumerate(words) if INTERPRETERS_RE.match(os.path.basename(w))), None)
        in_place = os.path.basename(words[at]) in ("perl", "ruby") if at is not None else False
        if at is not None and not (in_place and any(IN_PLACE_FLAG_RE.match(w) for w in words[at + 1:])):
            script_args = words[at + 1:]
            name = script_writes("\n".join(script_args + own_bodies), script_args, cwd, targets)
            if name:
                return name
        if program == "git":
            written = git_discards(args, cwd, targets)
            if written:
                return written
            continue
        if program in ("sed", "perl", "ruby"):
            args = without_script(args)
        hits = [w for w in args if targets.is_target(cwd, w.split("=")[-1])]
        if not hits:
            continue
        name = hits[-1]
        if program in ("cp", "install") and not targets.is_target(cwd, args[-1]):
            continue
        if program in REPLACES_OR_REMOVES or program == "tee":
            return name
        if program == "dd" and any(w.startswith("of=") for w in hits):
            return name
        if program in ("sed", "perl", "ruby") and any(IN_PLACE_FLAG_RE.match(w) for w in args):
            return name
    return None


SCRIPT_OPTION_RE = re.compile(r"^(?:-\w*[ef]|--expression|--file)$")   # sed/perl/ruby: the next word is a script


def without_script(args):
    """The words of a `sed`/`perl`/`ruby` call without its script: the word after `-e`/`-f` (also `-pie`), else the
    first word that is no option. A script such as `s/a/b/` is no path (review of W-113)."""
    out, skip, given = [], False, any(SCRIPT_OPTION_RE.match(w) for w in args)
    for w in args:
        if skip:
            skip = False
        elif SCRIPT_OPTION_RE.match(w):
            out.append(w)
            skip = True
        elif not given and not w.startswith("-"):
            given = True
        else:
            out.append(w)
    return out


def git_discards(args, cwd, targets):
    """The target a `git <args>` call writes, or None: `checkout`/`restore`/`stash` of a target path (its
    uncommitted lines; `git restore --staged` only unstages), or, in a directory that is a target, those commands,
    `reset --hard` and `clean` on the whole checkout (the directory is returned). `-C <dir>` moves the directory."""
    directory, rest = cwd, list(args)
    while rest and rest[0].startswith("-"):
        option = rest.pop(0)
        if option in ("-C", "-c") and rest:
            value = rest.pop(0)
            if option == "-C":
                directory = resolve_dir(directory, value) if directory or os.path.isabs(value) else None
    if not rest:
        return None
    sub, sub_args = rest[0], rest[1:]
    unstage_only = sub == "restore" and "--staged" in sub_args and not {"--worktree", "-W"} & set(sub_args)
    discards = sub in DISCARDING_GIT and not unstage_only
    if discards:
        hit = next((w for w in sub_args if targets.is_target(directory, w)), None)
        if hit:
            return hit
    whole = discards or sub == "clean" or (sub == "reset" and "--hard" in sub_args)
    return directory if whole and directory and targets.is_target(directory, ".") else None


def check_shell_write(event):
    """[Reason] of a shell command that writes into a tracker folder (any repository; the command or its cwd must
    name `-tracker`, as the folder `<checkout>-tracker` does, before anything is parsed) or, else, a task file of the
    guard's repository."""
    command = event.tool_input.get("command") if isinstance(event.tool_input, dict) else None
    if not isinstance(command, str) or not WRITE_HINT_RE.search(command):
        return []
    if TRACKER_HINT in command or TRACKER_HINT in (event.cwd or ""):
        word = shell_write(command, TRACKER_TARGETS, event.cwd)
        if word is not None:
            return tracker_refusal(event, f"A shell command writes {word.split('=')[-1]} in a tracker folder")
    if not TASK_FILE_HINT_RE.search(command):
        return []
    name = writes_task_file(command, task_file_names(event.root), event.cwd)
    if name is None:
        return []
    way = TASK_FILE_WAY_FORWARD.format(task=_tasklib().shown_path(TASK_SCRIPT, config_of(event.root).root))
    return [Reason(event.root, f"A shell command writes the task file {name}. Use the edit tool for task files. {way}")]


TRACKER_WAY_FORWARD = ("Rule: agents change ticket state only through task.py, which locks the tracker folder and "
                       "commits each change at once; {who} edits it by hand. Way forward: make the change with "
                       "`{task}` (`{task} --help` lists its commands), or ask {who} (W-113).")


def tracker_refusal(event, what):
    """[Reason] refusing `what` (a write into a tracker folder) with the way forward."""
    tasklib, root = _tasklib(), config_of(event.root).root
    way = TRACKER_WAY_FORWARD.format(who=wording(event.root).who, task=tasklib.shown_path(TASK_SCRIPT, root))
    return [Reason(event.root, f"{what}. {way}")]


FILE_TOOLS = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}  # Claude Code: the path key


def check_tracker_edit(event):
    """[Reason] of a file tool (FILE_TOOLS) writing a file in a tracker folder (tasklib.tracker_folder_of; any
    repository, judged by the path). A relative path is taken from the cwd."""
    path = event.tool_input.get(FILE_TOOLS[event.tool]) if isinstance(event.tool_input, dict) else None
    if not isinstance(path, str) or not path:
        return []
    path = os.path.normpath(os.path.join(event.cwd, os.path.expanduser(path)))
    folder = _tasklib().tracker_folder_of(path)
    if folder is None:
        return []
    shown = _tasklib().shown_path(folder, config_of(event.root).root)
    return tracker_refusal(event, f"The {event.tool} tool writes {os.path.relpath(path, folder)} in the tracker "
                                  f"folder {shown}")


SPAWN_TOOLS = ("Agent", "Workflow", "spawn_agent")
CHECKS = {tool: [check_spawn] for tool in SPAWN_TOOLS}
CHECKS["Bash"] = [check_merge, check_shell_write]
CHECKS.update({tool: [check_tracker_edit] for tool in FILE_TOOLS})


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


def fail(root, error, may_pass, hint):
    """A broken guard: deny, unless it is a shell command that is no recognised merge or a file tool (`may_pass`
    without `hint`; then it passes and says so: a broken guard must not block every edit)."""
    w = wording(root)
    if may_pass and not hint:
        print(f"{w.label}: internal error, tool call passed: {error}", file=sys.stderr)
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
        fail(root, f"{type(e).__name__}: {e}", tool == "Bash" or tool in FILE_TOOLS, hint)
    return 0


if __name__ == "__main__":
    sys.exit(main())
