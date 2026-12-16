"""Shared parser for task trackers (`TASKS.md`), their markers and spec entries.

The one place that parses task files and runs git; `check_tasks.py`, the guard (`guard_*.py`), `compare.py`,
`install.py`, `task.py` and `grilling.py` import it (Python 3.11+ standard library only).
Everything specific to a repository comes from its `tracker.toml` (see "Config" below), read in its tracker folder.

Interface:
    find_up(start, marker, test) -> folder|None  nearest folder upward where `test(folder/marker)` holds
    find_root(start) -> root|None                nearest folder from `start` upward a `tracker.toml` describes
    config_path(root) -> path                    the `tracker.toml` of `root`: the tracker folder's copy of the same
        folder when there is one (W-117), else `root/tracker.toml`
    load_config(root) -> Config                  reads config_path(root) (a Config passes through); ConfigError
    find_config(root, start) -> Config           load_config(root), or with root None of find_root(start);
        ConfigError also when there is none ("… pass --root")
        Config(root, name, deciders (names), task_files (TaskFileRow(pattern, prefix), ...), local_paths|None,
        install_mode, docs_root|None (set by tracker_config))
        Config.in_tracker (moved by tracker_config), Config.docs_top (the checkout's root),
        Config.docs_folder(folder) (where documents named in a task file in `folder` are read),
        Config.shown(path) (relative to the checkout the config was found in)
        Config.prefixes, Config.rows_for(ticket_id) -> [TaskFileRow]
    rules(config) -> Rules                       ID pattern, the formats and evidence checks of every marker and the
        decider wording of a config (IDs carry its prefixes, markers name its deciders)
        Rules.worded {"status"|"spec": WordedMarker(forms {word: (shape, validator)}, ...)}; .shapes, .validators:
        those of the status marker
    markers(text) -> (match, head, value) ...    every marker `[<head>: <value>]` of a line, head in MARKER_HEADS, and
        a bare `[override]` (a malformed one)
    tick_spans(text) -> [(start, end)], outside_ticks(text, matches) -> match ...   the backtick spans of a line; the
        matches that do not start inside one
    shown_path(path, root) -> str                path relative to root when inside it, else absolute (messages)
    git(directory, *args, text=False, network=False, timeout=NETWORK_WAIT) -> CompletedProcess   the one git runner
        (`git -C directory <args>`); `network`: a fetch or push that never prompts (no terminal, no stdin) and gives
        up after `timeout` seconds (return code TIMED_OUT)
    git_lines(root, *args) -> [str]              the NUL-separated output of a git command run with `-z`; [] on
        failure
    git_folders(top) -> (git folder, common git folder)|None   read from `top/.git` without running git; the two
        differ in a linked worktree
    tracker_folder(top) -> folder|None           the checkout of the repository at `top` whose branch is `tracker`
        (W-107), read from the git folders' HEAD files without running git
    tracker_folder_of(path) -> folder|None       the tracker folder `path` is or lies in, for a repository one of whose
        checkouts holds `tracker.toml` at its top level (W-113); no git run
    tracker_config(config) -> Config             the config moved into the tracker folder, where the task files and
        their Done histories are read (`docs_root`: the checkout where documents named in entries are read); the
        config itself when the repository has no tracker folder or the config already lies in it
    TRACKER_BRANCH, TRACKER_HEAD                 the branch name `tracker` and its line in a `HEAD` file
    COMMIT_RE                                    a commit hash (7 to 40 hex digits)
    Every function below that takes `root` accepts a repository root (its `tracker.toml` is read) or a Config.
    tasks_files(root) -> [path]                  the config's task files that exist, in config order
    parse_tasks(path, text=None, *, config) -> TasksFile   parse a file, or given text (e.g. a staged version)
        TasksFile(path, entries: [Entry], config)
        Entry(id "<prefix><n>" or "", done bool, title str, section str, line int,
              lines [(line no, text)], status Status|None, override Override|None, issues [(line no, message)],
              route str|None, bad_route str|None, spec SpecMarker|None, spec_ref str|None)
            spec: the valid `[spec: <word> <evidence>]` of a spec's entry; spec_ref: the ID of a `Spec: <ID>` line
            (the entry of the ticket's spec; W-112)
        SpecMarker(word (new or one of GATE_WORDS), evidence str, line), .passes_gate
            route: the valid `[route: ...]` value; bad_route: the value of an invalid one (an issue too)
        Status(word in STATUS_ORDER, evidence [tokens, backticks stripped], line)
            .branch: branch of a `merged` marker; .commit: commit of a `reviewed`/`accepted` marker, else None
        Override(date "YYYY-MM-DD", words str, line)
    find_entry(root, ticket_id, project=None, parsed=None) -> (TasksFile, Entry) | None   raises AmbiguousEntry
    parsed_tasks(path, config, parsed) -> TasksFile|None   a task file parsed once per `parsed` dict (None: no file)
        `parsed`: dict path -> TasksFile that keeps each file parsed once across lookups.
        Searched: the task files whose prefix the ID carries; of a `*` row (one file per project folder) only
        `<project>`'s file when a project is given, else every one of them.
    write_atomic(path, text, executable=False)   write through a temporary file beside it
    read_file(path) -> text|None                 default reader (working tree)
    git_reader(root, ref=None) -> reader         reads the index (ref None) or commit `ref` of a git repository
    spec_entry(tasks_file, spec_id, read=read_file) -> Entry | None   the spec entry a ticket names (W-112)
    spec_gate(tasks_file, entry, read=read_file) -> SpecGate | None   why the entry's spec entry does not allow
        `ready` or later (none named, not found, not grilled); None when grilled. Used by every gate.
        SpecGate(kind SPEC_MISSING|SPEC_NOT_FOUND|SPEC_NOT_GRILLED, reason str)
    status_rank(word) -> int, NO_RANK            position in STATUS_ORDER; rank of "no status yet" (-1)
    merge_markers(root, parsed=None) -> MergeMarkers(merged {branch: [(path, entry)]}, covering [(path, entry)])
        from one parse of every task file: entries `merged` on each branch, entries whose `reviewed`/`accepted` names
        a commit; `parsed` as in find_entry
    staged_tasks_files(root) -> [rel path]       staged task files; check_staged(root) -> [Problem]
        the pre-commit check (errors of the staged files plus the rules that need `HEAD`; with a tracker folder, a
        task file or Done history added outside it, W-113)
    task_files_on_working_branch(checkout) -> [Problem]|None   that W-113 refusal alone (None: nothing judged)
    check_change(path, old, new, read, *, config) -> [Problem]   the problems that refuse changing one task file from
        text `old` to `new` (errors of the full check, move rules); check_staged and `task.py` apply it
    check_file(tasks_file, read=read_file) -> [Problem]   rules of one file in line order (no comparison with HEAD)
    check_workspace(root) -> [Problem]           check_file over tasks_files(root)
    done_history_path(tasks_path), history_ids(tasks_path, read, *, config) -> {id: line}   the `TASKS_Done.md` beside
        a task file; check_file reports IDs found in both and more than MAX_DONE Done entries
        Problem(path, line, severity "error"|"warning", message, group str|None, long_in Entry|None)
            group: the shared reason of spec-gate warnings (same spec, same reason), for grouped reports
            long_in: the entry whose line is over MAX_LINE
    long_lines(entry) -> [(line no, characters)]   the entry's lines over MAX_LINE
    split_blocked_by(text) -> (label match, [item]) | None   the `Blocked by:` list of one line
    blocked_by_items(entry) -> [(line no, item)]   the items of the entry's `Blocked by:` lists
    blocking_edge_problems(tasks_file, history, first) -> [Problem]   the blocking-edge errors of check_file: an item
        that is no ID of the file (typo, other prefix, backticks, ";"), a task blocked by itself, a blocker that is
        done (in the file or in the Done history) or missing, an entry under In progress whose blocker is not finished
    is_done(entry) -> bool                     `[x]` or under Done
    blocker_finished(entry, blocker) -> bool   done, or `reviewed` or later when `entry` is a spec ticket (W-68)
    done_blockers(tasks_file, entry, read) -> {id}   the `Blocked by` items of `entry` that are done (to take out)
    unfinished_blockers(tasks_file, entry, read) ->
        [message]   the `Blocked by` items that keep `entry` from starting
        (open and not finished, missing, no ID, itself), for the spawn guard

Config (`tracker.toml` at the repository root on branch `tracker`, outside this folder; config_path):
    name = "<repository name in messages>"
    deciders = ["<name>", ...]          names allowed in `accepted` and `override` markers and grilled evidence
    local_paths = "<file>"              optional: a markdown table `| <project> | `<path>` |` that maps folders
                                        outside the repository to a project (the guard's project of a directory)
    install_mode = "committed"          optional: "committed" (default) or "offered"; what install.py writes
                                        (personal or git-ignored files only, in the offered mode)
    [[tasks]]                           one row per task file, in order
    path = "TASKS.md"                   relative to the root; one `*` may stand for a whole folder name
    prefix = "T-"                       the ID prefix of its entries ("projects/*/TASKS.md": one file per project)

Only valid markers become `status`, `spec`, `route` or `override`; malformed ones land in `issues`. Markers inside
backtick spans and markdown link text (`[text](url)`) are ignored; so is text in brackets that `markers` does not yield.
A new marker of word and evidence: its head in MARKER_HEADS, its WordedMarker in Rules.worded and an Entry field named
like the head. Any other marker: its head, its format in the Rules and a branch in _parse_markers.

Spec entries (W-112): a ticket names its spec entry on a line `Spec: <ID>` and is gated by that entry's `[spec: …]`
marker (same task file, else its Done history); no document is opened (W-117). Marker shapes:
`[spec: new]`, `[spec: grilled (<where>, <decider> <date>)]`, `[spec: specced|ticketed — grilled (…)]`,
`[spec: diagnosed (<where>, <decider> <date>)]` (W-104).
"""
import datetime
import functools
import os
import re
import signal
import subprocess
from collections import namedtuple
from dataclasses import dataclass, field, replace
from typing import Callable, Optional

STATUS_ORDER = ("new", "ready", "merged", "reviewed", "accepted")
NO_RANK = -1  # rank of "no status yet": below every word of STATUS_ORDER
# The one step that may skip a word: a ticket without an integration branch never gets `merged` (W-84).
ALLOWED_SKIPS = {("ready", "reviewed")}
HIGHEST_START = "merged"  # the highest status an entry without an earlier marker may start at (W-84)
BRACKET_RE = re.compile(r"\[([^\[\]]*)\]")
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")

ENTRY_RE = re.compile(r"^- \[(?P<box>[ xX])\] (?P<rest>.*)$")
MAX_LINE = 300
MAX_DONE = 10          # Done entries kept in a TASKS.md; older ones move to TASKS_Done.md beside it
DONE_HISTORY = "TASKS_Done.md"
DONE_SECTION = "Done"      # the section of finished entries
SECTION_RE = re.compile(r"^## +(?P<name>.+?)\s*$")


def status_rank(word):
    """Position of a status word in STATUS_ORDER."""
    return STATUS_ORDER.index(word)


CONFIG_FILE = "tracker.toml"
PREFIX_RE = re.compile(r"^[A-Za-z]+-$")
NAME_RE = re.compile(r"^[^\s\[\]<>()\"|]+$")
COMMITTED, OFFERED = "committed", "offered"   # the values of `install_mode`
INSTALL_MODES = (COMMITTED, OFFERED)


class ConfigError(Exception):
    """The repository's `tracker.toml` is missing or invalid."""


@dataclass(frozen=True)
class TaskFileRow:
    """One row of `[[tasks]]`: a path relative to the repository root, with at most one `*` as a whole folder name
    (one task file per folder, e.g. per project), and the ID prefix of its entries."""
    pattern: str
    prefix: str

    @property
    def around_star(self):
        """(before, after) around the `*` folder (`projects/`, `/TASKS.md`), or None for a single file."""
        if "*" not in self.pattern:
            return None
        before, after = self.pattern.split("*", 1)
        return before, after

    def path_of(self, root, folder):
        """The task file of `folder` (the `*` part)."""
        before, after = self.around_star
        return os.path.join(root, before + folder + after)

    def paths(self, root):
        """The paths it names: the single file, or one per folder in the `*` place, sorted (existing or not)."""
        if self.around_star is None:
            return [os.path.join(root, self.pattern)]
        base = os.path.join(root, self.around_star[0])
        return [self.path_of(root, d) for d in sorted(os.listdir(base))] if os.path.isdir(base) else []

    def matches(self, rel):
        """Whether a path relative to the root (with `/`) is one this row names."""
        if self.around_star is None:
            return rel == self.pattern
        before, after = self.around_star
        return re.fullmatch(re.escape(before) + r"[^/]+" + re.escape(after), rel) is not None


@dataclass(frozen=True)
class Config:
    """A repository's `tracker.toml`: where its task files are, their ID prefixes, who decides, its name."""
    root: str                       # absolute path of the folder that holds `tracker.toml`
    name: str                       # the repository's name in messages
    deciders: tuple                 # names allowed in `accepted` and `override` markers
    task_files: tuple               # (TaskFileRow, ...) in config order
    local_paths: Optional[str] = None  # optional table `| item | `path` |` mapping folders outside to a project
    install_mode: str = COMMITTED     # how install.py writes the hooks: "committed" (default) or "offered"
    docs_root: Optional[str] = None   # tracker_config: the checkout's folder of `root`, where documents named in
                                      # entries (ticket docs, specs) are read; None: in `root` itself

    @property
    def in_tracker(self):
        """True for a config tracker_config moved into the repository's tracker folder."""
        return self.docs_root is not None

    def docs_folder(self, folder):
        """Where the documents named in a task file in `folder` are read: the same folder in `docs_root` for a config
        moved into the tracker, else `folder`."""
        if not self.in_tracker:
            return folder
        return os.path.normpath(os.path.join(self.docs_root, os.path.relpath(folder, self.root)))

    @property
    def docs_top(self):
        """The folder of `tracker.toml` in the checkout the config was found in: where documents are read, also for
        a config moved into the tracker folder (W-112)."""
        return self.docs_root or self.root

    def shown(self, path):
        """A path for messages, relative to the checkout the config was found in (a tracker file as
        `../<checkout>-tracker/…`)."""
        return os.path.relpath(path, self.docs_top)

    @property
    def prefixes(self):
        return tuple(dict.fromkeys(t.prefix for t in self.task_files))

    def rows_for(self, ticket_id):
        """The `[[tasks]]` rows whose prefix the ID carries."""
        return [t for t in self.task_files if ticket_id.startswith(t.prefix)]


def shown_path(path, root):
    """`path` relative to `root` when it lies inside it, else absolute (for messages)."""
    path, root = os.path.abspath(path), os.path.abspath(root)
    return os.path.relpath(path, root) if path.startswith(root + os.sep) else path


def write_atomic(path, text, executable=False):
    """Write `text` to `path` through a temporary file beside it, so a reader never sees half a file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    if executable:
        os.chmod(tmp, 0o755)
    os.replace(tmp, path)


def find_up(start, marker, test=os.path.isfile):
    """The nearest folder from `start` upward (the path as given, made absolute) where `test(<folder>/marker)` holds,
    or None."""
    here = os.path.abspath(start)
    while True:
        if test(os.path.join(here, marker)):
            return here
        up = os.path.dirname(here)
        if up == here:
            return None
        here = up


def git_folders(top):
    """(git folder, common git folder) of the repository whose top level is `top`, read from `top/.git` without
    running git: a `.git` folder is both; a `.git` file (linked worktree, submodule) names the git folder on its
    `gitdir:` line, and that folder's `commondir` file names the common one (none: the git folder itself). Real
    paths; None when `top/.git` is neither a folder nor a file with a readable `gitdir:` line."""
    dot = os.path.join(top, ".git")
    if os.path.isdir(dot):
        real = os.path.realpath(dot)
        return real, real
    try:
        with open(dot, encoding="utf-8") as f:
            line = f.readline().strip()
    except (OSError, UnicodeDecodeError):
        return None
    if not line.startswith("gitdir:"):
        return None
    gitdir = os.path.realpath(os.path.join(top, line[len("gitdir:"):].strip()))
    try:
        with open(os.path.join(gitdir, "commondir"), encoding="utf-8") as f:
            return gitdir, os.path.realpath(os.path.join(gitdir, f.read().strip()))
    except (OSError, UnicodeDecodeError):
        return gitdir, gitdir


def main_checkout(top):
    """The main checkout of the repository whose top level is `top` (the folder holding its common `.git` folder), or
    None: outside a readable repository, or a submodule (its common git folder lies in the superproject). No git
    run. Twin: `scripts/tracker_tooling.py` where this tooling is kept, which must find it before importing it."""
    folders = git_folders(top)
    if folders is None or os.path.basename(folders[1]) != ".git":
        return None
    return os.path.dirname(folders[1])


def _checkouts(top):
    """[(top-level folder, git folder)] of every checkout of the repository whose top level is `top`: `top` first,
    then the main checkout and the linked worktrees named in the common git folder (`worktrees/<name>/gitdir`), each
    once and only when its folder exists. Read without running git. A submodule's own main checkout is not found (its
    common git folder lies in the superproject's `.git/modules/`), unless it is `top`. `top` outside a readable
    repository: only `top`, with git folder None."""
    top = os.path.realpath(top)
    folders = git_folders(top)
    if folders is None:
        return [(top, None)]
    found = [(top, folders[0])]
    common = folders[1]
    if os.path.basename(common) == ".git":
        found.append((os.path.dirname(common), common))
    listed = os.path.join(common, "worktrees")
    try:
        names = sorted(os.listdir(listed))
    except OSError:
        names = []
    for name in names:
        try:
            with open(os.path.join(listed, name, "gitdir"), encoding="utf-8") as f:
                dot_git = f.read().strip()
        except (OSError, UnicodeDecodeError):
            continue
        found.append((os.path.dirname(os.path.realpath(os.path.join(listed, name, dot_git))),
                      os.path.join(listed, name)))
    seen, out = set(), []
    for checkout, gitdir in found:
        if checkout not in seen and os.path.isdir(checkout):
            seen.add(checkout)
            out.append((checkout, gitdir))
    return out


TRACKER_BRANCH = "tracker"   # the branch that holds a repository's ticket state (W-107, ADR-global-0033)
TRACKER_HEAD = f"ref: refs/heads/{TRACKER_BRANCH}"


def tracker_folder(top):
    """The top-level folder of the checkout of the repository at `top` (any of its checkouts) whose branch is
    `tracker`, or None: each checkout's `HEAD` file in its git folder is read, no git run. A folder that no longer
    exists is skipped (_checkouts)."""
    for checkout, gitdir in _checkouts(top):
        if gitdir is None:
            continue
        try:
            with open(os.path.join(gitdir, "HEAD"), encoding="utf-8") as f:
                head = f.readline().strip()
        except (OSError, UnicodeDecodeError):
            continue
        if head == TRACKER_HEAD:
            return checkout
    return None


def repository_tracker(path):
    """The tracker folder (tracker_folder) of the repository with a checkout that holds `path` (which need not exist
    yet), or None: without a checkout on `tracker`, or when no checkout of it holds `tracker.toml` at its top level
    (another repository's branch named `tracker` is not a tracker). No git run (W-129)."""
    top = find_up(os.path.realpath(path), ".git", os.path.exists)
    folder = tracker_folder(top) if top else None
    return folder if folder and any(os.path.isfile(os.path.join(c, CONFIG_FILE)) for c, _ in _checkouts(top)) else None


def tracker_folder_of(path):
    """The tracker folder (repository_tracker) that `path` is or lies in, or None (W-113)."""
    folder = repository_tracker(path)
    return folder if folder and find_up(os.path.realpath(path), ".git", os.path.exists) == folder else None


def _same_folder(config):
    """(real root, its top level) of `config`: the folder that holds `tracker.toml` and the top level of the checkout
    holding it; top None outside a repository."""
    root = os.path.realpath(config.root)
    return root, find_up(root, ".git", os.path.exists)


def _moved(config, root, top, checkout):
    """The folder of `root` (relative to its top level `top`) in another `checkout`, or None when it is `root` itself
    or does not exist there."""
    folder = os.path.normpath(os.path.join(checkout, os.path.relpath(root, top)))
    return folder if folder != root and os.path.isdir(folder) else None


def tracker_config(config):
    """The config moved into the tracker folder (tracker_folder) of the repository holding `config.root`: its root
    the same folder (relative to the top level) in the tracker checkout, so the task files and their Done histories
    are read there, and `docs_root` the original root (real path), where documents named in entries are read (specs
    and ticket docs stay on the working branches). A config found in the tracker folder itself keeps its root and
    reads documents in the main checkout's same folder (W-115). The config itself when there is no tracker folder,
    the folder does not exist in it, or `config` was moved already."""
    if config.in_tracker:
        return config
    root, top = _same_folder(config)
    tracker = tracker_folder(top) if top else None
    if tracker is not None and tracker == top:
        # found in the tracker folder itself (its tooling run from elsewhere, W-115): documents are read in the
        # same folder of the main checkout, else in the tracker folder
        main = main_checkout(top)
        docs = _moved(config, root, top, main) if main else None
        return replace(config, root=root, docs_root=docs or root)
    folder = _moved(config, root, top, tracker) if tracker else None
    return config if folder is None else replace(config, root=folder, docs_root=root)


def find_root(start):
    """The nearest folder from `start` upward that a `tracker.toml` describes (config_path: its own, or the one in the
    same folder of the repository's tracker folder, W-121), or None. A checkout whose working branch holds no
    `tracker.toml` is thus still the root: documents are read there, not where the tooling lies."""
    return find_up(start, ".", lambda folder: os.path.isfile(config_path(os.path.dirname(folder))))


def config_path(root):
    """The `tracker.toml` that describes the folder `root` of a checkout: the one in the same folder of the
    repository's tracker folder when that holds one (the tracker copy wins, W-117), else `root`'s own. No git run."""
    real = os.path.realpath(root)
    top = find_up(real, ".git", os.path.exists)
    tracker = tracker_folder(top) if top else None
    if tracker is not None and tracker != top:
        moved = os.path.join(tracker, os.path.relpath(real, top), CONFIG_FILE)
        if os.path.isfile(moved):
            return moved
    return os.path.join(root, CONFIG_FILE)


def load_config(root):
    """The Config of the folder `root` (a Config passes through), read from config_path(root); its root stays
    `root`. Raises ConfigError."""
    if isinstance(root, Config):
        return root
    import tomllib
    root = os.path.abspath(root)
    path = config_path(root)
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except OSError as e:
        raise ConfigError(f"{path}: cannot read ({e.strerror or e})") from None
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path}: {e}") from None

    def bad(message):
        return ConfigError(f"{path}: {message}")

    name, deciders, rows = data.get("name"), data.get("deciders"), data.get("tasks")
    if not isinstance(name, str) or not name.strip():
        raise bad("`name` must be a non-empty string")
    if (not isinstance(deciders, list) or not deciders
            or not all(isinstance(d, str) and NAME_RE.match(d) for d in deciders)):
        raise bad("`deciders` must be a non-empty list of names without spaces")
    if not isinstance(rows, list) or not rows:
        raise bad("`[[tasks]]` must list at least one task file")
    task_files = []
    for row in rows:
        pattern, prefix = (row.get("path"), row.get("prefix")) if isinstance(row, dict) else (None, None)
        if not isinstance(pattern, str) or not pattern or os.path.isabs(pattern) or ".." in pattern.split("/"):
            raise bad(f"`[[tasks]]` path {pattern!r} must be a path relative to the repository root")
        if pattern.count("*") > 1 or ("*" in pattern and "*" not in pattern.split("/")):
            raise bad(f"`[[tasks]]` path {pattern!r}: at most one `*`, standing for a whole folder name")
        if not isinstance(prefix, str) or not PREFIX_RE.match(prefix):
            raise bad(f"`[[tasks]]` prefix {prefix!r} must be letters and a dash, e.g. \"T-\"")
        task_files.append(TaskFileRow(pattern, prefix))
    local_paths = data.get("local_paths")
    if local_paths is not None and not isinstance(local_paths, str):
        raise bad("`local_paths` must be a path relative to the repository root")
    install_mode = data.get("install_mode", COMMITTED)
    if install_mode not in INSTALL_MODES:
        raise bad(f"`install_mode` must be one of {', '.join(repr(m) for m in INSTALL_MODES)}")
    return Config(root, name.strip(), tuple(deciders), tuple(task_files), local_paths, install_mode)


def find_config(root, start):
    """The Config of `root`, or with root None of the nearest folder from `start` upward holding a `tracker.toml`.
    Raises ConfigError, also when no such folder exists."""
    where = root or find_root(start)
    if where is None:
        raise ConfigError(f"no {CONFIG_FILE} in a folder above {start}; pass --root")
    return load_config(where)


@dataclass(frozen=True)
class WordedMarker:
    """The format of a marker `[<head>: <word> <evidence>]` (status, spec) and how it is read."""
    label: str                      # in front of the word in messages: "", "spec "
    forms: dict                     # word -> (marker shape, validator: judged text -> bool), in order
    read: Callable                  # the text after `<head>:` -> (word in lower case, what its validator judges)
    make: Callable                  # (word, what was judged, line) -> the parsed marker (Status, SpecMarker)
    deciders_note: tuple = ()       # the words whose message ends in "(<repository> deciders)"


@dataclass(frozen=True)
class Rules:
    """The marker rules for a config's ID prefixes and deciders, and the wording that names the deciders."""
    id_re: re.Pattern
    override_re: re.Pattern
    spec_ref_re: re.Pattern         # `Spec: <ID>`: the entry of the spec a ticket names (W-112)
    worded: dict                    # marker head -> WordedMarker: "status", "spec"
    override_shape: str             # the shape of an override marker
    route_shape: str                # the shapes of a route marker, "… or …"
    marker_name: str                # "Andreas", "<Andreas|Thomas>", "<decider>"
    who: str                        # "Andreas", "Andreas or Thomas", "a decider"
    words: str                      # "Andreas's words", "the words of Andreas or Thomas", "a decider's words"

    @property
    def shapes(self):
        """Status word -> marker shape, for every word of STATUS_ORDER."""
        return {word: shape for word, (shape, _) in self.worded["status"].forms.items()}

    @property
    def validators(self):
        """Status word -> (evidence -> bool), for every word of STATUS_ORDER."""
        return {word: valid for word, (_, valid) in self.worded["status"].forms.items()}


@functools.lru_cache(maxsize=None)
def _rules_for(prefixes, deciders):
    ids = "|".join(re.escape(p) for p in prefixes)
    names = "|".join(re.escape(d) for d in deciders)
    if len(deciders) == 1:
        marker_name, who = deciders[0], deciders[0]
        words = f"{who}'s words"
    else:
        marker_name, who = "<" + "|".join(deciders) + ">", " or ".join(deciders)
        words = f"the words of {who}"
    return Rules(
        id_re=re.compile(rf"^(?P<id>(?:{ids})\d+)\b"),
        override_re=re.compile(rf'^override:\s*(?:{names})\s+(\S+)\s+"([^"]*\S[^"]*)"\s*$'),
        # text in backticks between `Spec:` and the ID (the spec's path, say) is passed over
        spec_ref_re=re.compile(rf"\bSpec:(?:\s|`[^`]*`)*(?P<id>(?:{ids})\d+)\b"),
        worded={"status": _status_marker(marker_name, deciders), "spec": _spec_marker(marker_name, names)},
        override_shape=f'[override: {marker_name} <date> "<their words>"]',
        route_shape=" or ".join(f"[route: {r}]" for r in ROUTES),
        marker_name=marker_name, who=who, words=words)


def _status_marker(marker_name, deciders):
    """The WordedMarker of `[status: …]`; judged are the tokens after the word, backticks stripped."""
    def read(value):
        tokens = [t.strip("`") for t in value.split()]
        return (tokens[0].lower(), tokens[1:]) if tokens else ("", [])

    return WordedMarker("", {                                   # in STATUS_ORDER
        "new": ("[status: new]", lambda ev: not ev),
        "ready": ("[status: ready]", lambda ev: not ev),
        "merged": ("[status: merged <commit> <branch> <date>]",
                   lambda ev: len(ev) == 3 and bool(COMMIT_RE.match(ev[0])) and _is_date(ev[2])),
        "reviewed": ("[status: reviewed <review doc> <commit> <date>]",
                     lambda ev: bool(ev) and ev[0].endswith(".md") and _commit_and_date(ev[1:])),
        "accepted": (f"[status: accepted {marker_name} <commit> <date>]",
                     lambda ev: bool(ev) and ev[0] in deciders and _commit_and_date(ev[1:])),
    }, read, Status, deciders_note=("accepted",))


def _spec_marker(marker_name, names):
    """The WordedMarker of `[spec: …]` (W-112); judged is the whole text after `spec:`, word included, since the
    evidence of a later word names `grilled` itself (`ticketed — grilled (…)`)."""
    grilled_re = re.compile(rf"grilled \([^()]*, (?:{names}) \d{{4}}-\d{{2}}-\d{{2}}\)")
    diagnosed_re = re.compile(rf"^diagnosed \([^()]*, (?:{names}) \d{{4}}-\d{{2}}-\d{{2}}\)")

    def grilled(text):
        return grilled_re.search(text) is not None

    def read(value):
        text = value.strip()
        return (text.split(None, 1)[0].lower() if text else ""), text

    def make(word, text, line):
        return SpecMarker(word, text[len(word):].strip(), line)

    who = f"{marker_name} <YYYY-MM-DD>"
    return WordedMarker("spec ", {                              # in the order of the flow
        "new": ("[spec: new]", lambda text: len(text.split()) == 1),
        "grilled": (f"[spec: grilled (<where>, {who})]", grilled),
        "specced": (f"[spec: specced — grilled (<where>, {who})]", grilled),
        "ticketed": (f"[spec: ticketed — grilled (<where>, {who})]", grilled),
        DIAGNOSED_WORD: (f"[spec: diagnosed (<where>, {who})]", lambda text: diagnosed_re.search(text) is not None),
    }, read, make)


def rules(config):
    """The Rules of a Config: IDs carry its prefixes, markers name its deciders."""
    return _rules_for(config.prefixes, config.deciders)


@dataclass
class Entry:
    id: str
    done: bool
    title: str
    section: str
    line: int
    lines: list = field(default_factory=list)  # [(line number, text)], title line first
    status: Optional["Status"] = None
    override: Optional["Override"] = None
    route: Optional[str] = None  # the valid `[route: ...]` value, else None
    bad_route: Optional[str] = None  # the value of an invalid `[route: ...]` marker (also in issues), else None
    issues: list = field(default_factory=list)  # [(line number, message)] found while parsing markers
    spec: Optional["SpecMarker"] = None  # the valid `[spec: …]` marker of a spec's entry (W-112), else None
    spec_ref: Optional[str] = None  # the ID after `Spec:`: the entry of the spec this ticket names (W-112), else None


@dataclass
class SpecMarker:
    """The `[spec: <word> <evidence>]` marker of a spec's entry (W-112): its status with its evidence."""
    word: str                       # new, grilled, specced, ticketed (or diagnosed, W-104)
    evidence: str                   # the text after the word, as written
    line: int

    @property
    def passes_gate(self):
        return self.word in GATE_WORDS


@dataclass
class Status:
    word: str
    evidence: list  # tokens after the word, backticks stripped
    line: int

    @property
    def branch(self):
        """The branch of a `merged <commit> <branch> <date>` status, else None."""
        return self._field("branch")

    @property
    def commit(self):
        """The commit a `reviewed` or `accepted` marker covers; None for other words and for the commit-less
        shape of before W-76 (valid only in Done entries, see check_file)."""
        return self._field("commit")

    def _field(self, name):
        """The evidence token that EVIDENCE_LAYOUT places under `name` for this word, else None."""
        needs, fields = EVIDENCE_LAYOUT.get(self.word, (0, {}))
        at = fields.get(name)
        return self.evidence[at] if at is not None and len(self.evidence) >= needs else None


@dataclass
class Override:
    date: str
    words: str
    line: int


@dataclass
class TasksFile:
    path: str
    entries: list
    config: Config                  # the config it was parsed with (prefixes, deciders)


def parse_tasks(path, text=None, *, config):
    """Parse a task file (or the given text). IDs carry the config's prefixes and markers name its deciders."""
    marker_rules = rules(config)
    if text is None:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    entries, section, current = [], "", None
    for no, raw in enumerate(text.splitlines(), 1):
        m = SECTION_RE.match(raw)
        if m:
            section, current = m.group("name"), None
            continue
        m = ENTRY_RE.match(raw)
        if m:
            idm = marker_rules.id_re.match(m.group("rest"))
            rest = m.group("rest")
            current = Entry(id=idm.group("id") if idm else "", done=m.group("box") != " ",
                            title=rest[idm.end():].strip() if idm else rest, section=section, line=no,
                            lines=[(no, raw)])
            entries.append(current)
        elif current is not None and raw[:1] in (" ", "\t") and raw.strip():
            current.lines.append((no, raw))
        else:
            current = None
    for e in entries:
        _parse_markers(e, marker_rules, config.name)
    return TasksFile(path=path, entries=entries, config=config)


def _is_date(token):
    try:
        datetime.date.fromisoformat(token)
        return re.fullmatch(r"\d{4}-\d{2}-\d{2}", token) is not None
    except ValueError:
        return False


def tick_spans(text):
    """The (start, end) of every backtick span of a line."""
    return [m.span() for m in re.finditer(r"`[^`]*`", text)]


def outside_ticks(text, matches):
    """The regex `matches` of `text` that do not start inside a backtick span: text in backticks is quoted code, no
    marker and no reference."""
    ticks = tick_spans(text)
    return (m for m in matches if not any(a <= m.start() < b for a, b in ticks))


MARKER_HEADS = ("status", "spec", "route", "override")


def markers(text):
    """(match, head in lower case, value) of every marker `[<head>: <value>]` of a line, head in MARKER_HEADS: not in
    backticks and not markdown link text. A bracket without a colon is no marker, except a bare `[override]`, which
    counts as a malformed one."""
    start = len("- [ ]") if ENTRY_RE.match(text) else 0     # skips the entry checkbox
    for m in outside_ticks(text, BRACKET_RE.finditer(text, start)):
        head, colon, value = m.group(1).partition(":")
        head = head.strip().lower()
        if head in MARKER_HEADS and (colon or head == "override") and not text.startswith("(", m.end()):
            yield m, head, value.strip()


# Where each word's marker holds the commit and branch: word -> (evidence tokens needed, {field: position}).
# `reviewed` and `accepted` need three tokens because their commit-less shape of before W-76 has two (valid only in
# Done entries, see check_file).
EVIDENCE_LAYOUT = {
    "merged": (2, {"branch": 1}),
    "reviewed": (3, {"commit": 1}),
    "accepted": (3, {"commit": 1}),
}
# The words whose marker names the commit it covers (Status.commit). Their commit-less shape `... <date>]` still
# parses, so Done entries stay valid; check_file refuses it on every other entry.
COMMIT_WORDS = tuple(word for word, (_, fields) in EVIDENCE_LAYOUT.items() if "commit" in fields)


def _commit_and_date(ev):
    """`<commit> <date>`, or the commit-less `<date>` of before W-76."""
    return (len(ev) == 2 and bool(COMMIT_RE.match(ev[0])) and _is_date(ev[1])) or (len(ev) == 1 and _is_date(ev[0]))


# The values of the `[route: ...]` marker a claimed spec ticket carries (W-77).
ROUTES = ("/implement-spec", "/implement")


def _parse_markers(e, marker_rules, repo):
    """Read every marker of an entry and its `Spec: <ID>` reference; a malformed marker becomes an issue."""
    found = {head: [] for head in marker_rules.worded}
    deciders = f" ({repo} deciders)"
    for no, text in e.lines:
        for m, head, value in markers(text):
            if head in found:
                kind = marker_rules.worded[head]
                word, judged = kind.read(value)
                shape, valid = kind.forms.get(word, (None, None))
                if valid is None:
                    e.issues.append((no, f"unknown {head} word '{word}' (allowed: {', '.join(kind.forms)})"))
                elif not valid(judged):
                    e.issues.append((no, f"wrong evidence for {kind.label}'{word}': write {shape}"
                                         f"{deciders if word in kind.deciders_note else ''}"))
                else:
                    found[head].append(kind.make(word, judged, no))
            elif head == "route":
                value = value.strip("`")
                if value in ROUTES:
                    e.route = value
                else:
                    e.bad_route = value
                    e.issues.append((no, f"unknown route '{value}': write {marker_rules.route_shape}"))
            elif head == "override":
                o = marker_rules.override_re.match(m.group(1).strip())
                if o and _is_date(o.group(1)):
                    e.override = Override(o.group(1), o.group(2), no)
                else:
                    e.issues.append((no, f"override must read {marker_rules.override_shape}{deciders}"))
        if e.spec_ref is None:
            ref = next(outside_ticks(text, marker_rules.spec_ref_re.finditer(text)), None)
            e.spec_ref = ref.group("id") if ref else None
    for head, parsed in found.items():
        if len(parsed) > 1:
            e.issues.append((parsed[1].line, f"an entry carries at most one {head} marker"))
        setattr(e, head, parsed[0] if parsed else None)


GRILLED_WORDS = ("grilled", "specced", "ticketed")
# W-104: a /diagnosing-bugs diagnosis whose result a decider confirmed passes the spec gate like a grilled spec
# (its entry's `[spec: diagnosed (<where>, <decider> <date>)]`); it is no grilled spec, so `grilling.py` does not
# check it.
DIAGNOSED_WORD = "diagnosed"
GATE_WORDS = GRILLED_WORDS + (DIAGNOSED_WORD,)   # the status words that pass the spec gate with their evidence


TICK_RE = re.compile(r"`([^`]+)`")


def one_line(text):
    """`text` on one line, runs of white space made one space (messages, marker texts)."""
    return " ".join(text.split())


def read_file(path):
    """The default reader: a file's text in the working tree, or None if it cannot be read."""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


NETWORK_WAIT = 10    # seconds a git fetch or push may take before it counts as an unreachable remote (W-111)
TIMED_OUT = -999     # the return code of a network git run that got no answer in time (no real exit code)


def git(directory, *args, text=False, input=None, network=False, timeout=NETWORK_WAIT, env=None):
    """Run `git -C directory <args>` (with `input` on stdin); the completed process (bytes output, or str with
    `text`). Never raises on a non-zero exit; raises OSError when git cannot be started. The one git runner of this
    folder. `network`: the command talks to a remote, so it must never wait for a person: no terminal (a session of
    its own, so ssh cannot ask for a passphrase), no stdin, no credential prompt; after `timeout` seconds it and the
    programs it started are killed and the return code is TIMED_OUT. `env`: variables set for this run on top of the
    environment."""
    if not network:
        return subprocess.run(["git", "-C", directory, *args], capture_output=True, text=text, input=input,
                              env={**os.environ, **env} if env else None)
    env = {**os.environ, **(env or {}), "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    with subprocess.Popen(["git", "-C", directory, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=text, env=env, start_new_session=True) as p:
        try:
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (AttributeError, OSError):       # Windows (no process groups), or already gone
                p.kill()
            try:
                p.communicate(timeout=1)            # a child that outlives git may hold the pipes open
            except subprocess.TimeoutExpired:
                pass
            note = f"no answer within {timeout:.0f} s"
            return subprocess.CompletedProcess(p.args, TIMED_OUT, "" if text else b"", note if text else note.encode())
    return subprocess.CompletedProcess(p.args, p.returncode, out, err)


def git_reader(root, ref=None):
    """A reader for the version of files in a git repository: the index (staged) when ref is None, else the commit
    `ref` (e.g. "HEAD"). Returns path -> text, or None when the file is not in that version."""
    def read(path):
        rel = os.path.relpath(os.path.abspath(path), root).replace(os.sep, "/")
        r = git(root, "show", f"{ref or ''}:./{rel}")  # "./": relative to root, also when root is below the toplevel
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    return read


class AmbiguousEntry(Exception):
    """More than one entry carries the ticket ID in the searched scope: `ticket_id`, `where` (`<file>:<line>, …`
    relative to the repository root) and `found` [(TasksFile, Entry)] of every candidate."""

    def __init__(self, ticket_id, where, found):
        super().__init__(f"{ticket_id} is ambiguous: {where}")
        self.ticket_id, self.where, self.found = ticket_id, where, found


def find_entry(root, ticket_id, project=None, parsed=None):
    """(TasksFile, Entry) of the entry with this ID, or None. `root` is a repository root or its Config. The ID is
    looked up in the task files whose prefix it carries: a single file always; a `*` row (one file per project
    folder) only in `<project>`'s file when a project is given, else in every one of them.
    Raises AmbiguousEntry when the ID occurs more than once in that scope (IDs of a `*` row are per project).
    `parsed` is an optional dict (path -> TasksFile) that keeps each file parsed once across several lookups."""
    config = load_config(root)
    parsed = {} if parsed is None else parsed
    paths = []
    for row in config.rows_for(ticket_id):
        if row.around_star is not None and project is not None:
            paths.append(row.path_of(config.root, project))
        else:
            paths += row.paths(config.root)
    found = []
    for path in dict.fromkeys(paths):
        tf = parsed_tasks(path, config, parsed)
        if tf is not None:
            found += [(tf, e) for e in tf.entries if e.id == ticket_id]
    if len(found) > 1:
        where = ", ".join(f"{os.path.relpath(tf.path, config.root)}:{e.line}" for tf, e in found)
        raise AmbiguousEntry(ticket_id, where, found)
    return found[0] if found else None


def parsed_tasks(path, config, parsed):
    """The TasksFile of `path` parsed with `config`, kept in `parsed` (path -> TasksFile) so it is parsed once; None
    when the file does not exist."""
    if path not in parsed:
        if not os.path.isfile(path):
            return None
        parsed[path] = parse_tasks(path, config=config)
    return parsed[path]


def tasks_files(root):
    """The task files of a repository (root or Config) that exist, in config order."""
    config = load_config(root)
    found = [p for row in config.task_files for p in row.paths(config.root)]
    return [p for p in dict.fromkeys(found) if os.path.isfile(p)]


MergeMarkers = namedtuple("MergeMarkers", "merged covering")


def merge_markers(root, parsed=None):
    """What the merge guard judges by, from one parse of every task file (`root`: a repository root or its Config):
    MergeMarkers(merged {branch: [(tasks file, entry)]} of the tickets `merged` (not yet reviewed) on each branch,
    covering [(tasks file, entry)] of the tickets whose `reviewed`/`accepted` marker names a commit). `parsed`: an
    optional dict path -> TasksFile, filled as in find_entry, so later lookups do not parse a file again."""
    config = load_config(root)
    parsed = {} if parsed is None else parsed
    merged, covering = {}, []
    for path in tasks_files(config):
        if path not in parsed:
            parsed[path] = parse_tasks(path, config=config)
        for entry in parsed[path].entries:
            if entry.status and entry.status.branch:
                merged.setdefault(entry.status.branch, []).append((path, entry))
            elif entry.status and entry.status.commit:
                covering.append((path, entry))
    return MergeMarkers(merged, covering)


@dataclass
class Problem:
    path: str
    line: int
    severity: str  # "error" or "warning"
    message: str
    group: Optional[str] = None  # shared reason of spec-gate warnings, so a report can group them per spec
    long_in: Optional[Entry] = None  # the entry whose line is too long (W-127), None for every other problem


SPEC_MISSING, SPEC_NOT_FOUND, SPEC_NOT_GRILLED = "no spec", "not found", "not grilled"


@dataclass(frozen=True)
class SpecGate:
    """Why a spec does not allow `ready` or later: its kind and the reason as callers show it."""
    kind: str                       # SPEC_MISSING, SPEC_NOT_FOUND or SPEC_NOT_GRILLED
    reason: str


def spec_gate(tf, entry, read=read_file):
    """The one spec gate: a SpecGate when the spec of `entry` does not allow `ready` or later, or None when it is
    grilled or later. The ticket names its spec entry on a line `Spec: <ID>` (W-112); that entry's `[spec: …]`
    marker decides (same task file, else its Done history, read with `read`). No document is opened (W-117).
    Callers add their own wording and severity."""
    if entry.spec_ref is None:
        return SpecGate(SPEC_MISSING, "names no spec entry; add a line `Spec: <ID>` naming the entry that carries "
                                      "its spec's [spec: …] marker")
    spec_id = entry.spec_ref
    spec = spec_entry(tf, spec_id, read)
    if spec is None:
        return SpecGate(SPEC_NOT_FOUND, f"spec entry {spec_id} not found")
    shape, _ = rules(tf.config).worded["spec"].forms["grilled"]
    if spec.spec is None:
        return SpecGate(SPEC_NOT_GRILLED, f"spec entry {spec_id} carries no valid [spec: …] marker; it passes with "
                                          f"{shape}")
    if not spec.spec.passes_gate:
        return SpecGate(SPEC_NOT_GRILLED, f"spec entry {spec_id} is not grilled ([spec: {spec.spec.word}]); it "
                                          f"passes with {shape}")
    return None


def spec_entry(tf, spec_id, read=read_file):
    """The entry `spec_id` that a ticket of `tf` names as its spec (W-112): in the same task file, else its Done
    history (read with `read`); None when it is not found."""
    found = next((e for e in tf.entries if e.id == spec_id), None)
    if found is not None:
        return found
    history = done_history_path(tf.path)
    text = read(history)
    if text is not None:
        found = next((e for e in parse_tasks(history, text, config=tf.config).entries if e.id == spec_id), None)
    return found


BLOCKED_BY = "Blocked by"
BLOCKED_BY_RE = re.compile(rf"\b{BLOCKED_BY}:", re.IGNORECASE)
BLOCKED_BY_SEP_RE = re.compile(r"\s*(?:,\s*and\b|,|&|\band\b)\s*")    # "a, b & c", "a, b, and c"
IN_PROGRESS = "In progress"


def split_blocked_by(text):
    """(label match, [item]) of the `Blocked by:` list on one line, None without one: the rest of the line, split at
    commas, "&" and "and" ("a, b, and c" too); empty items are dropped. A label in backticks is text."""
    m = next(outside_ticks(text, BLOCKED_BY_RE.finditer(text)), None)
    if not m:
        return None
    return m, [i.strip() for i in BLOCKED_BY_SEP_RE.split(text[m.end():]) if i.strip()]


def blocked_by_items(entry):
    """(line number, item) of every item of a `Blocked by:` list of the entry (split_blocked_by)."""
    found = []
    for no, text in entry.lines:
        split = split_blocked_by(text)
        if split:
            found += [(no, item) for item in split[1]]
    return found


def is_done(entry):
    return entry.done or entry.section == DONE_SECTION


FINISHED_FOR_SPEC = "reviewed"   # a spec ticket's blocker counts as finished from this status on (W-68)


def blocker_finished(entry, blocker):
    """Whether `blocker` (an entry of the same task file) counts as finished for `entry`: it is done, or `entry` is a
    spec ticket (has a status marker) and the blocker's status is `reviewed` or later (W-68). A blocker found only in
    the Done history is done; a missing one is never finished: both are the caller's to tell apart (_blocker_edges)."""
    if is_done(blocker):
        return True
    return (entry.status is not None and blocker.status is not None
            and status_rank(blocker.status.word) >= status_rank(FINISHED_FOR_SPEC))


def _open_state(entry, blocker):
    """Why an open blocker is not finished for `entry`."""
    if blocker.status is None:
        return f"which is still open (line {blocker.line})"
    if entry.status is None:
        return (f"which is still open at status '{blocker.status.word}' (line {blocker.line}; a plain task needs its "
                f"blocker in Done)")
    return (f"which is at status '{blocker.status.word}' (line {blocker.line}; a spec ticket needs its blocker "
            f"{FINISHED_FOR_SPEC} or later, or done)")


BlockerEdge = namedtuple("BlockerEdge", "line bid kind message")  # bid: None for an item that is no ID


def _blocker_edges(tf, entry, history, first):
    """A BlockerEdge for every `Blocked by` item of `entry` except an open blocker that is finished. Kinds: 'not-id'
    (no ID of this file), 'self', 'missing', 'done' (finished, but to be removed from the list) and 'open' (open and
    not finished: blocker_finished)."""
    id_re = rules(tf.config).id_re
    found = []
    for no, item in blocked_by_items(entry):
        m = id_re.match(item)
        if not m or m.end() != len(item):
            found.append(BlockerEdge(no, None, "not-id",
                          f"{entry.id}: {BLOCKED_BY} item '{item}' is not an ID of this task file; list only IDs of "
                          f"this file, separated by commas, or move the note out of {BLOCKED_BY}"))
            continue
        bid = m.group("id")
        blocker = first.get(bid)
        if bid == entry.id:
            found.append(BlockerEdge(no, bid, "self",
                                     f"{entry.id} is {BLOCKED_BY} itself; remove {bid} from {BLOCKED_BY}"))
        elif blocker is None and bid not in history:
            found.append(BlockerEdge(no, bid, "missing",
                          f"{entry.id}: {BLOCKED_BY} {bid}, which does not exist; remove {bid} from {BLOCKED_BY}"))
        elif blocker is None or is_done(blocker):
            where = f" (in {DONE_HISTORY})" if blocker is None else ""
            found.append(BlockerEdge(no, bid, "done",
                          f"{entry.id}: {BLOCKED_BY} {bid}, which is done{where}; remove {bid} from {BLOCKED_BY}"))
        elif not blocker_finished(entry, blocker):
            found.append(BlockerEdge(no, bid, "open", f"{BLOCKED_BY} {bid}, {_open_state(entry, blocker)}"))
    return found


def blocking_edge_problems(tf, history, first):
    """Errors for the `Blocked by` edges of the open entries of a task file (`history`: IDs of its Done history,
    `first`: ID -> first entry of the file): an item that is no ID of the file, a task blocked by itself, a blocker
    that is done or does not exist, and an entry under In progress whose blocker is not finished (blocker_finished)."""
    problems = []
    for e in tf.entries:
        if not e.id or is_done(e):
            continue
        for edge in _blocker_edges(tf, e, history, first):
            message = edge.message
            if edge.kind == "open":
                if e.section != IN_PROGRESS:
                    continue
                message = (f"{e.id} is under {IN_PROGRESS} but {message}; finish {edge.bid} first or move {e.id} "
                           f"back to Open")
            problems.append(Problem(tf.path, edge.line, "error", message))
    return problems


def done_blockers(tf, entry, read=read_file):
    """The `Blocked by` items of `entry` that are done (in the file or its Done history): the ones claiming and the
    checker take out of the list."""
    if not blocked_by_items(entry):
        return set()
    history = history_ids(tf.path, read, config=tf.config)
    return {edge.bid for edge in _blocker_edges(tf, entry, history, _first_by_id(tf.entries)) if edge.kind == "done"}


def unfinished_blockers(tf, entry, read=read_file):
    """Messages for every `Blocked by` item of `entry` that keeps it from starting: an open blocker that is not
    finished (blocker_finished), a missing blocker, an item that is no ID of the file, the entry itself. A done
    blocker counts as finished (the checker asks to remove it). For the spawn guard (W-68)."""
    if not blocked_by_items(entry):
        return []   # the common case: no Done history to read
    history = history_ids(tf.path, read, config=tf.config)
    return [edge.message for edge in _blocker_edges(tf, entry, history, _first_by_id(tf.entries))
            if edge.kind != "done"]


def _first_by_id(entries):
    """ID -> its first entry, in file order."""
    found = {}
    for e in entries:
        if e.id:
            found.setdefault(e.id, e)
    return found


def long_lines(entry):
    """[(line number, characters)] of the entry's lines over MAX_LINE: warned about, never refused (W-127)."""
    return [(no, len(text)) for no, text in entry.lines if len(text) > MAX_LINE]


def check_file(tf, read=read_file):
    problems = []

    def add(line, message, severity="error", group=None, long_in=None):
        problems.append(Problem(tf.path, line, severity, message, group, long_in))

    first_seen = {}         # ID -> line of its first entry
    first = _first_by_id(tf.entries)
    history = history_ids(tf.path, read, config=tf.config)
    done_seen = 0
    for e in tf.entries:
        if e.id in first_seen:
            add(e.line, f"duplicate ID {e.id} (first at line {first_seen[e.id]})")
        elif e.id in history:
            add(e.line, f"duplicate ID {e.id} (also in {DONE_HISTORY} line {history[e.id]})")
        elif e.id:
            first_seen[e.id] = e.line
        if e.section == DONE_SECTION:
            done_seen += 1
            if done_seen == MAX_DONE + 1:
                total = sum(1 for x in tf.entries if x.section == DONE_SECTION)
                add(e.line, f"{total} Done entries (keep {MAX_DONE}); move the oldest to {DONE_HISTORY}",
                    "warning")
        for no, length in long_lines(e):
            add(no, f"line has {length} characters (limit {MAX_LINE}); move long material into a linked doc",
                "warning", long_in=e)
        for no, message in e.issues:
            add(no, f"{e.id}: {message}")
        if e.status and e.status.word in COMMIT_WORDS and e.status.commit is None and not is_done(e):
            add(e.status.line, f"{e.id}: '{e.status.word}' marker names no commit: write "
                               f"{rules(tf.config).shapes[e.status.word]} with the commit the review covered")
        # a done ticket can no longer be started: its spec gate is moot (W-117, Andreas 2026-12-15)
        if e.status and status_rank(e.status.word) >= status_rank("ready") and e.override is None and not is_done(e):
            gate = spec_gate(tf, e, read)
            if gate:
                not_grilled = gate.kind == SPEC_NOT_GRILLED
                add(e.line, f"{e.id}: status '{e.status.word}' but {gate.reason}"
                            f"{'; awaiting review' if not_grilled else ''}", "warning",
                    group=gate.reason if not_grilled else None)
        if e.section == IN_PROGRESS and e.status is not None and e.route is None and e.bad_route is None:
            add(e.line, f"{e.id}: under {IN_PROGRESS} with a status marker but no route marker: write "
                        f"{rules(tf.config).route_shape}", "warning")
        if e.done and e.section != DONE_SECTION:
            add(e.line, f"{e.id or 'entry'} is [x] outside Done (section {e.section or 'none'})", "warning")
    problems += blocking_edge_problems(tf, history, first)
    return sorted(problems, key=lambda p: p.line)


def done_history_path(tasks_path):
    """The Done history beside a `TASKS.md`: older Done entries, newest first; read only when needed."""
    return os.path.join(os.path.dirname(tasks_path), DONE_HISTORY)


def history_ids(tasks_path, read=read_file, *, config):
    """IDs in the Done history beside a `TASKS.md` -> first line; {} if there is none. Its content is not checked."""
    text = read(done_history_path(tasks_path))
    ids = {}
    if text:
        for e in parse_tasks(done_history_path(tasks_path), text, config=config).entries:
            if e.id:
                ids.setdefault(e.id, e.line)
    return ids


def check_workspace(root):
    """check_file over every task file of a repository (root or Config)."""
    config = load_config(root)
    problems = []
    for path in tasks_files(config):
        problems += check_file(parse_tasks(path, config=config))
    return problems


def git_lines(root, *args):
    r = git(root, *args)
    return [p for p in r.stdout.decode("utf-8", "replace").split("\0") if p] if r.returncode == 0 else []


def staged_tasks_files(root):
    """Paths relative to the root of the added, copied, modified or renamed task files in the index (those the
    config names; a staged Done history counts for the task file beside it). `root` (a repository root or its
    Config) may be below the git toplevel; only files below it are listed."""
    config = load_config(root)
    names = git_lines(config.root, "diff", "--cached", "--name-only", "--relative", "--diff-filter=ACMR", "-z")
    found = {}
    for name in names:
        rel = _task_file_for(name, config.task_files)
        if rel:
            found[rel] = None
    return list(found)


def _task_file_for(name, rows):
    """The task file (path relative to the root) that the file `name` is or whose Done history it is, or None."""
    if name.rsplit("/", 1)[-1] == DONE_HISTORY:
        folder = name[: -len(DONE_HISTORY)]
        candidates = (folder + os.path.basename(row.pattern) for row in rows)
    else:
        candidates = (name,)
    return next((c for c in candidates if any(row.matches(c) for row in rows)), None)


def task_files_on_working_branch(checkout):
    """W-113, W-121: in a repository with a tracker folder, a commit in any other checkout may not add or change a task
    file or a Done history (ticket state lives only in the tracker folder; a branch made before the migration may
    still carry one, and may only remove it); [Problem] per such file staged as added or changed in the folder
    `checkout` (a repository root), with the task-file patterns of its config (config_path: the tracker folder's).
    None when the repository has no tracker folder or the commit is made in it: nothing is judged here. Paths in the
    problems keep `checkout` as given (a symlink is not resolved). Raises ConfigError for a missing or invalid
    config."""
    shown, root = os.path.abspath(checkout), os.path.realpath(checkout)
    top = find_up(root, ".git", os.path.exists)
    tracker = tracker_folder(top) if top else None
    if tracker is None or tracker == top:
        return None
    rows = load_config(root).task_files
    task = shown_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "task.py"), root)
    lines = git_lines(root, "diff", "--cached", "--name-status", "--relative", "--diff-filter=ACMR", "-z")
    staged, i = [], 0
    while i < len(lines):  # -z name-status: status, then one path (two for a copy or rename: the new one counts)
        status = lines[i]
        i += 3 if status[:1] in "CR" else 2
        staged.append(("added" if status[:1] in "ACR" else "changed", lines[i - 1]))
    return [Problem(os.path.join(shown, name), 1, "error",
                    f"{name} {how} on a working branch; ticket state lives in the tracker folder "
                    f"{os.path.relpath(tracker, root)} and changes only through `{task}`. Way forward: "
                    f"git restore --staged {name}")
            for how, name in staged if _task_file_for(name, rows)]


def _first_entries(path, text, config):
    """id -> first entry of a TASKS.md text (None text: nothing)."""
    return _first_by_id(parse_tasks(path, text, config=config).entries) if text is not None else {}


def _one_step(word, target):
    """True when status `word` moves to `target` without a skip: the next word, or an allowed skip."""
    return status_rank(target) == status_rank(word) + 1 or (word, target) in ALLOWED_SKIPS


def _next_step(word, target):
    """The furthest status word below `target` that `word` reaches in one step."""
    return max((w for w in STATUS_ORDER if status_rank(w) < status_rank(target) and _one_step(word, w)),
               key=status_rank)


def _set_first(steps):
    """The way forward of a skip refusal: "set 'a' or 'b' first", naming the evidence `reviewed` needs."""
    names = [f"'{w}'" for w in steps]
    listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]
    return f"set {listed}{' (with review doc and commit)' if steps == ['reviewed'] else ''} first"


def _move_problems(path, tf, old, staged):
    """The rules that need `HEAD` for one staged file: `old` is id -> entry of HEAD. No status moves backward,
    a status marker is never removed, no step is skipped (except ALLOWED_SKIPS; an entry without an earlier marker
    starts at HIGHEST_START or below), and a move to `ready` or later needs a spec grilled or later first."""
    problems = []
    words = rules(tf.config).words

    def err(line, message):
        problems.append(Problem(path, line, "error", message))

    ready = status_rank("ready")
    for e in tf.entries:
        if not e.id or e.override is not None:
            continue
        prev = old.get(e.id)
        had = prev is not None and prev.status is not None
        if e.status is None:
            if had:
                err(e.line,
                    f"{e.id}: status marker '{prev.status.word}' removed; a status is never reset or skipped "
                    f"(override needs {words})")
            continue
        new_i = status_rank(e.status.word)
        old_i = status_rank(prev.status.word) if had else NO_RANK
        if new_i < old_i:
            err(e.status.line, f"{e.id}: status moves backward from '{prev.status.word}' to '{e.status.word}'; "
                               f"statuses only move forward (override needs {words})")
        elif had and new_i > old_i + 1 and (prev.status.word, e.status.word) not in ALLOWED_SKIPS:
            err(e.status.line, f"{e.id}: status skips from '{prev.status.word}' to '{e.status.word}'; "
                               f"no step is skipped: {_set_first([_next_step(prev.status.word, e.status.word)])} "
                               f"(override needs {words})")
        elif not had and new_i > status_rank(HIGHEST_START):
            starts = list(STATUS_ORDER[:status_rank(HIGHEST_START) + 1])
            before = [w for w in starts if _one_step(w, e.status.word)] or starts
            err(e.status.line, f"{e.id}: status '{e.status.word}' without an earlier marker skips steps; an entry "
                               f"starts at {', '.join(starts)}: {_set_first(before)} (override needs {words})")
        if new_i >= ready > old_i:
            gate = spec_gate(tf, e, staged)
            if gate:
                err(e.status.line, f"{e.id}: cannot move to '{e.status.word}': {gate.reason}; a spec must be grilled "
                                   f"or later first (override needs {words})")
    return problems


def check_staged(root):
    """Pre-commit check (`root`: a repository root or its Config): the problems that refuse a commit. For every
    staged task file all full-check errors (judged against the staged version of its spec and ticket docs), plus
    the rules that need `HEAD` (see `_move_problems`). A valid override in the entry lifts the move rules. An
    existing entry without a valid marker in `HEAD` (none or malformed) is judged as a move from nothing:
    it may start at `new`, `ready` or `merged` (HIGHEST_START), any higher word is a skip. Deleting a whole entry
    is allowed. In a repository with a tracker folder, a commit outside it may not add or change a task file or a
    Done history, and that refusal is all that is judged there (W-113, W-121)."""
    config = load_config(root)
    on_branch = task_files_on_working_branch(config.root)
    if on_branch is not None:
        return on_branch
    problems = []
    staged, head = git_reader(config.root), git_reader(config.root, "HEAD")
    for rel in staged_tasks_files(config):
        path = os.path.join(config.root, rel)
        text = staged(path)
        if text is None:
            continue
        problems += check_change(path, head(path), text, staged, config=config)
    return problems


def check_change(path, old, new, read=read_file, *, config):
    """The problems that refuse a change of the task file `path` from the text `old` (None: a new file) to `new`:
    every error of the full check of `new` and the move rules (_move_problems). `read` reads its spec and ticket
    docs and its Done history. The pre-commit check (check_staged) and `task.py` apply it."""
    tf = parse_tasks(path, new, config=config)
    return ([p for p in check_file(tf, read) if p.severity == "error"]
            + _move_problems(path, tf, _first_entries(path, old, config), read))
