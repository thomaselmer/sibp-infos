"""Shared parser for task trackers (`TASKS.md`), their markers and spec headers.

The one place that parses task files and runs git; `check_tasks.py`, `guard.py`, `compare.py`, `install.py`,
`task.py` and `grilling.py` import it (Python 3.11+ standard library only).
Everything specific to a repository comes from `tracker.toml` at its root (see "Config" below).

Interface:
    find_up(start, marker, test) -> folder|None  nearest folder upward where `test(folder/marker)` holds
    find_root(start) -> root|None                nearest folder from `start` upward holding `tracker.toml`
    load_config(root) -> Config                  reads `root/tracker.toml` (a Config passes through); ConfigError
    find_config(root, start) -> Config           load_config(root), or with root None of find_root(start);
        ConfigError also when there is none ("… pass --root")
        Config(root, name, deciders (names), task_files (TaskFileRow(pattern, prefix), ...), local_paths|None,
        install_mode, docs_root|None (set by tracker_config))
        Config.in_tracker (moved by tracker_config), Config.docs_top (the checkout's root),
        Config.docs_folder(folder) (where documents named in a task file in `folder` are read), Config.shown(path) (relative to the checkout the config was found in)
        Config.prefixes, Config.rows_for(ticket_id) -> [TaskFileRow]
    rules(config) -> Rules                       ID pattern, status shapes and evidence validators, override and
        grilled patterns and decider wording of a config (IDs carry its prefixes, markers name its deciders)
    shown_path(path, root) -> str                path relative to root when inside it, else absolute (messages)
    git(directory, *args, text=False, network=False, timeout=NETWORK_WAIT) -> CompletedProcess   the one git runner
        (`git -C directory <args>`); `network`: a fetch or push that never prompts (no terminal, no stdin) and gives
        up after `timeout` seconds (return code TIMED_OUT)
    git_lines(root, *args) -> [str]              the NUL-separated output of a git command run with `-z`; [] on
        failure
    git_folders(top) -> (git folder, common git folder)|None   read from `top/.git` without running git; the two
        differ in a linked worktree
    worktree_configs(config) -> [Config]         the config moved to the same folder in every other checkout of its
        repository (main checkout and linked worktrees, read from the common git folder; no git run; W-106)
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
              legacy str|None, route str|None, bad_route str|None, spec SpecMarker|None, spec_ref str|None)
            spec: the valid `[spec: <word> <evidence>]` of a spec's entry; spec_ref: the ID of a `Spec: <ID>` line
            (the entry of the ticket's spec; W-112)
        SpecMarker(word in SPEC_WORDS, evidence str, line), .passes_gate
            route: the valid `[route: ...]` value; bad_route: the value of an invalid one (an issue too);
            legacy: first old-style marker, "ready-for-agent" or a bare status word ("merged")
        Status(word in STATUS_ORDER, evidence [tokens, backticks stripped], line)
            .branch: branch of a `merged` marker; .commit: commit of a `reviewed`/`accepted` marker, else None
        Override(date "YYYY-MM-DD", words str, line)
    find_entry(root, ticket_id, project=None, parsed=None) -> (TasksFile, Entry) | None   raises AmbiguousEntry
    parsed_tasks(path, config, parsed) -> TasksFile|None   a task file parsed once per `parsed` dict (None: no file)
        `parsed`: dict path -> TasksFile that keeps each file parsed once across lookups.
        Searched: the task files whose prefix the ID carries; of a `*` row (one file per project folder) only
        `<project>`'s file when a project is given, else every one of them.
    read_file(path) -> text|None                 default reader (working tree)
    git_reader(root, ref=None) -> reader         reads the index (ref None) or commit `ref` of a git repository
    spec_for(tasks_file, entry, read=read_file) -> Spec | None
    spec_entry(tasks_file, spec_id, read=read_file) -> Entry | None   the spec entry a ticket names (W-112)
    spec_gate(tasks_file, entry, read=read_file) -> SpecGate | None   why the entry's spec does not allow `ready`
        or later; None when grilled. Used by every gate.
        SpecGate(kind SPEC_MISSING|SPEC_NOT_FOUND|SPEC_NOT_GRILLED, reason str)
    status_rank(word) -> int, NO_RANK            position in STATUS_ORDER; rank of "no status yet" (-1)
    merge_markers(root, parsed=None) -> MergeMarkers(merged {branch: [(path, entry)]}, covering [(path, entry)])
        from one parse of every task file: entries `merged` on each branch, entries whose `reviewed`/`accepted` names
        a commit; `parsed` as in find_entry
    staged_tasks_files(root) -> [rel path]       staged task files; check_staged(root) -> [Problem]
        the pre-commit check (errors of the staged files plus the rules that need `HEAD`; with a tracker folder, a
        task file or Done history added outside it, W-113)
    added_on_working_branch(checkout) -> [Problem]|None   that W-113 refusal alone, with the tracker config's
        patterns; also for a working branch without a `tracker.toml` (None: nothing judged)
    check_change(path, old, new, read, *, config) -> [Problem]   the problems that refuse changing one task file from
        text `old` to `new` (errors of the full check, move rules); check_staged and `task.py` apply it
    spec_status(path, read=read_file, *, config) -> Spec
        Spec(path, found bool, word str|None, evidence str|None, passes_gate bool)
    check_file(tasks_file, read=read_file) -> [Problem]   rules of one file in line order (no comparison with HEAD)
    check_workspace(root) -> [Problem]           check_file over tasks_files(root)
    done_history_path(tasks_path), history_ids(tasks_path, read, *, config) -> {id: line}   the `TASKS_Done.md` beside
        a task file; check_file reports IDs found in both and more than MAX_DONE Done entries
        Problem(path, line, severity "error"|"warning", message, group str|None)
            group: the shared reason of spec-gate warnings (same spec, same reason), for grouped reports
    split_blocked_by(text) -> (label match, [item]) | None   the `Blocked by:` list of one line
    blocked_by_items(entry) -> [(line no, item)]   the items of the entry's `Blocked by:` lists
    blocking_edge_problems(tasks_file, history, first) -> [Problem]   the blocking-edge errors of check_file: an item
        that is no ID of the file (typo, other prefix, backticks, ";"), a task blocked by itself, a blocker that is
        done (in the file or in the Done history) or missing, an entry under In progress whose blocker is not finished
    is_done(entry) -> bool                     `[x]` or under Done
    blocker_finished(entry, blocker) -> bool   done, or `reviewed` or later when `entry` is a spec ticket (W-68)
    done_blockers(tasks_file, entry, read) -> {id}   the `Blocked by` items of `entry` that are done (to take out)
    unfinished_blockers(tasks_file, entry, read, copies) ->
        [message]   the `Blocked by` items that keep `entry` from starting
        (open and not finished, missing, no ID, itself), for the spawn guard

Config (`tracker.toml` at the repository root, outside this folder):
    name = "<repository name in messages>"
    deciders = ["<name>", ...]          names allowed in `accepted` and `override` markers and grilled evidence
    local_paths = "<file>"              optional: a markdown table `| <project> | `<path>` |` that maps folders
                                        outside the repository to a project (the guard's project of a directory)
    install_mode = "committed"          optional: "committed" (default) or "offered"; what install.py writes
                                        (personal or git-ignored files only, in the offered mode)
    [[tasks]]                           one row per task file, in order
    path = "TASKS.md"                   relative to the root; one `*` may stand for a whole folder name
    prefix = "T-"                       the ID prefix of its entries ("projects/*/TASKS.md": one file per project)

Only valid markers become `status` / `override`; malformed ones land in `issues` (legacy markers also set
`legacy`). Markers inside backtick spans and markdown link text (`[text](url)`) are ignored.

Spec entries (W-112): an entry with a `Spec: <ID>` line is gated by the `[spec: …]` marker of that entry (same task
file, else its Done history); none of its documents is opened. Marker shapes:
`[spec: new]`, `[spec: grilled (<where>, <decider> <date>)]`, `[spec: specced|ticketed — grilled (…)]`,
`[spec: diagnosed (<where>, <decider> <date>)]` (W-104). Entries without `Spec: <ID>` keep the document path below
until the migration gives every ticket one (W-115, W-116).

Spec resolution (spec_for): a backticked path after the word "spec" in the entry wins; otherwise the backticked
`.md` docs of the entry are tried in order (title line first, then indented lines), and the first one whose
`Spec:` line, or failing that `Parent:` line, names a backticked path gives the spec. Paths are relative to the
task file's folder (for a config of tracker_config: the same folder in `docs_root`), falling back to the ticket doc's
folder. A reader passed as `read` is used for every doc, so a
staged or committed task file is judged against the same version of its docs.
"""
import datetime
import functools
import os
import re
import signal
import subprocess
from collections import namedtuple
from dataclasses import dataclass, field, replace
from typing import Optional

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
    run. Twin: `scripts/tracker_tooling.py` of ai-workspace, which must find the tooling before importing it."""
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


def tracker_folder_of(path):
    """The tracker folder (tracker_folder) that `path` is or lies in, or None: the top level of the checkout holding
    `path` (which need not exist yet) when its branch is `tracker` and one checkout of the repository holds
    `tracker.toml` at its top level
    (another repository's branch named `tracker` is not a tracker). No git run (W-113)."""
    real = os.path.realpath(path)
    top = find_up(real, ".git", os.path.exists)
    if top is None or tracker_folder(top) != top:
        return None
    return top if any(os.path.isfile(os.path.join(c, CONFIG_FILE)) for c, _ in _checkouts(top)) else None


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


def worktree_configs(config):
    """The Config of the same folder (`tracker.toml` relative to the checkout's top level) in every other checkout of
    the repository holding `config.root` (_checkouts), where that folder exists; [] outside a repository. Each
    worktree has its own copy of the task files: a ticket's state can differ between them (W-106). Only the root
    moves: the copies are read with this config (its task files, prefixes and deciders), not the other worktree's
    own `tracker.toml`."""
    root, top = _same_folder(config)
    if top is None:
        return []
    folders = (_moved(config, root, top, checkout) for checkout, _ in _checkouts(top)[1:])
    return [replace(config, root=folder) for folder in folders if folder is not None]


def find_root(start):
    """The nearest folder from `start` upward that holds a `tracker.toml`, or None."""
    return find_up(start, CONFIG_FILE)


def load_config(root):
    """The Config of `root/tracker.toml` (a Config passes through). Raises ConfigError."""
    if isinstance(root, Config):
        return root
    import tomllib
    root = os.path.abspath(root)
    path = os.path.join(root, CONFIG_FILE)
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
class Rules:
    """The marker rules for a config's ID prefixes and deciders, and the wording that names the deciders."""
    id_re: re.Pattern
    override_re: re.Pattern
    grilled_re: re.Pattern
    diagnosed_re: re.Pattern
    spec_ref_re: re.Pattern         # `Spec: <ID>`: the entry of the spec a ticket names (W-112)
    shapes: dict                    # status word -> marker shape, for every word of STATUS_ORDER
    validators: dict                # status word -> (evidence -> bool), for every word of STATUS_ORDER
    marker_name: str                # "Andreas", "<Andreas|Thomas>", "<decider>"
    who: str                        # "Andreas", "Andreas or Thomas", "a decider"
    words: str                      # "Andreas's words", "the words of Andreas or Thomas", "a decider's words"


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
    shapes = {word: shape for word, (shape, _) in STATUS_RULES.items()}
    validators = {word: valid for word, (_, valid) in STATUS_RULES.items()}
    shapes["accepted"] = f"[status: accepted {marker_name} <commit> <date>]"
    validators["accepted"] = lambda ev: bool(ev) and ev[0] in deciders and _commit_and_date(ev[1:])
    return Rules(
        id_re=re.compile(rf"^(?P<id>(?:{ids})\d+)\b"),
        override_re=re.compile(rf'^override:\s*(?:{names})\s+(\S+)\s+"([^"]*\S[^"]*)"\s*$'),
        # grilled evidence may follow a later word (`ticketed — grilled (…)`); diagnosed is the status word itself
        grilled_re=re.compile(rf"grilled \([^()]*, (?:{names}) \d{{4}}-\d{{2}}-\d{{2}}\)"),
        diagnosed_re=re.compile(rf"^diagnosed \([^()]*, (?:{names}) \d{{4}}-\d{{2}}-\d{{2}}\)"),
        spec_ref_re=re.compile(rf"\bSpec:\s*(?P<id>(?:{ids})\d+)\b"),
        shapes=shapes, validators=validators, marker_name=marker_name, who=who, words=words)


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
    legacy: Optional[str] = None  # old-style marker: "ready-for-agent", "merged", … (first one); None
    spec: Optional["SpecMarker"] = None  # the valid `[spec: …]` marker of a spec's entry (W-112), else None
    spec_ref: Optional[str] = None  # the ID after `Spec:`: the entry of the spec this ticket names (W-112), else None


@dataclass
class SpecMarker:
    """The `[spec: <word> <evidence>]` marker of a spec's entry (W-112): its status with the evidence of today's
    `Status:` line."""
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


def _brackets(text):
    """Bracketed spans of a line that do not start inside a backtick span and are not markdown link text;
    skips the entry checkbox."""
    ticks = [m.span() for m in re.finditer(r"`[^`]*`", text)]
    start = len("- [ ]") if ENTRY_RE.match(text) else 0
    for m in BRACKET_RE.finditer(text, start):
        if text.startswith("(", m.end()):
            continue
        if not any(a <= m.start() < b for a, b in ticks):
            yield m.group(1).strip()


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


# The status words that name no decider, in STATUS_ORDER: (marker shape, evidence validator). `accepted` names a
# decider of the config, so its shape and validator are made with the Rules (see _rules_for).
STATUS_RULES = {
    "new": ("[status: new]", lambda ev: not ev),
    "ready": ("[status: ready]", lambda ev: not ev),
    "merged": ("[status: merged <commit> <branch> <date>]",
               lambda ev: len(ev) == 3 and bool(COMMIT_RE.match(ev[0])) and _is_date(ev[2])),
    "reviewed": ("[status: reviewed <review doc> <commit> <date>]",
                 lambda ev: bool(ev) and ev[0].endswith(".md") and _commit_and_date(ev[1:])),
}
LEGACY_READY = "ready-for-agent"
# The values of the `[route: ...]` marker a claimed spec ticket carries (W-77).
ROUTES = ("/implement-spec", "/implement")
ROUTE_SHAPES = " or ".join(f"[route: {r}]" for r in ROUTES)


def _parse_markers(e, marker_rules, repo):
    statuses = []
    for no, text in e.lines:
        for inner in _brackets(text):
            head = inner.split(":", 1)[0].strip().lower()
            if head == "status":
                tokens = [t.strip("`") for t in inner.split(":", 1)[1].split()]
                word, ev = (tokens[0].lower(), tokens[1:]) if tokens else ("", [])
                if word not in marker_rules.validators:
                    e.issues.append((no, f"unknown status word '{word}' (allowed: {', '.join(STATUS_ORDER)})"))
                elif not marker_rules.validators[word](ev):
                    where = f" ({repo} deciders)" if word == "accepted" else ""
                    e.issues.append((no, f"wrong evidence for '{word}': write {marker_rules.shapes[word]}{where}"))
                else:
                    statuses.append(Status(word, ev, no))
            elif head == "route":
                value = inner.split(":", 1)[1].strip().strip("`")
                if value in ROUTES:
                    e.route = value
                else:
                    e.bad_route = value
                    e.issues.append((no, f"unknown route '{value}': write {ROUTE_SHAPES}"))
            elif head == "override":
                m = marker_rules.override_re.match(inner)
                if m and _is_date(m.group(1)):
                    e.override = Override(m.group(1), m.group(2), no)
                else:
                    e.issues.append(
                        (no, f'override must read [override: {marker_rules.marker_name} <date> "<their words>"]'
                             f" ({repo} deciders)"))
            else:
                first = re.split(r"[\s\-:,;]", inner, 1)[0].lower()
                if first in marker_rules.shapes:
                    e.issues.append((no, f"status written without 'status:': write {marker_rules.shapes[first]}"))
                    if e.legacy is None:
                        whole = re.split(r"[\s:,;]", inner, 1)[0].lower()
                        e.legacy = LEGACY_READY if whole == LEGACY_READY else first
    if len(statuses) > 1:
        e.issues.append((statuses[1].line, "an entry carries at most one status marker"))
    e.status = statuses[0] if statuses else None
    _parse_spec(e, marker_rules)


def _parse_spec(e, marker_rules):
    """The `[spec: …]` marker (validated as SPEC_SHAPES says) and the `Spec: <ID>` reference of an entry (W-112);
    both are read outside backtick spans only."""
    markers = []
    for no, text in e.lines:
        for inner in _brackets(text):
            head, colon, rest = inner.partition(":")
            if head.strip().lower() != "spec" or not colon:
                continue
            rest = rest.strip()
            word = rest.split(None, 1)[0].lower() if rest else ""
            evidence = rest[len(word):].strip()
            if word not in SPEC_WORDS:
                e.issues.append((no, f"unknown spec word '{word}' (allowed: {', '.join(SPEC_WORDS)})"))
            elif not _spec_evidence_ok(word, rest, evidence, marker_rules):
                e.issues.append((no, f"wrong evidence for spec '{word}': write {_spec_shape(word, marker_rules)}"))
            else:
                markers.append(SpecMarker(word, evidence, no))
        if e.spec_ref is None:
            outside = re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), text)
            m = marker_rules.spec_ref_re.search(outside)
            if m:
                e.spec_ref = m.group("id")
    if len(markers) > 1:
        e.issues.append((markers[1].line, "an entry carries at most one spec marker"))
    e.spec = markers[0] if markers else None


def _spec_evidence_ok(word, text, evidence, marker_rules):
    if word == "new":
        return not evidence
    if word == DIAGNOSED_WORD:
        return marker_rules.diagnosed_re.search(text) is not None
    return marker_rules.grilled_re.search(text) is not None


def _spec_shape(word, marker_rules):
    who = f"{marker_rules.marker_name} <YYYY-MM-DD>"
    if word == "new":
        return "[spec: new]"
    if word == DIAGNOSED_WORD:
        return f"[spec: diagnosed (<where>, {who})]"
    lead = "grilled" if word == "grilled" else f"{word} — grilled"
    return f"[spec: {lead} (<where>, {who})]"


GRILLED_WORDS = ("grilled", "specced", "ticketed")
# W-104: a /diagnosing-bugs diagnosis doc whose result a decider confirmed passes the spec gate like a grilled spec
# (`Status: diagnosed (<where>, <decider> <date>)`); it is no grilled spec, so `grilling.py` does not check it.
DIAGNOSED_WORD = "diagnosed"
GATE_WORDS = GRILLED_WORDS + (DIAGNOSED_WORD,)   # the status words that pass the spec gate with their evidence
SPEC_WORDS = ("new",) + GATE_WORDS               # the words of a `[spec: …]` marker (W-112)


@dataclass
class Spec:
    path: str                       # absolute path of the spec document
    found: bool                     # the document exists (in the version the reader reads)
    word: Optional[str] = None      # first word of its first `Status:` line, lowercased; None if there is none
    evidence: Optional[str] = None  # the evidence `grilled (…, <decider> <date>)` (or `diagnosed (…)`) on that line
    passes_gate: bool = False       # passes the spec gate: word is grilled, specced or ticketed with grilled
                                    # evidence, or diagnosed with diagnosed evidence


SPEC_IN_ENTRY_RE = re.compile(r"\bspec\b:?\s*`([^`]+)`", re.IGNORECASE)
TICK_RE = re.compile(r"`([^`]+)`")
HEADER_LINES = 15


def one_line(text):
    """`text` on one line, runs of white space made one space (for messages)."""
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


def _read_head(path, read, n=HEADER_LINES):
    text = read(path)
    return None if text is None else text.splitlines(keepends=True)[:n]


def spec_status(path, read=read_file, *, config):
    """The Spec of a document from its first `Status:` line (within the first lines); the grilled (or, for a
    diagnosis doc, diagnosed) evidence names one of the config's deciders."""
    head = _read_head(path, read)
    for line in head or []:
        if line.startswith("Status:"):
            text = line[len("Status:"):].strip()
            word = re.split(r"[\s(—.,;]", text, 1)[0].lower() or None
            r = rules(config)
            m = r.diagnosed_re.search(text) if word == DIAGNOSED_WORD else r.grilled_re.search(text)
            evidence = m.group(0) if m else None
            passes = word in GATE_WORDS and evidence is not None
            return Spec(path, True, word, evidence, passes)
    return Spec(path, head is not None)


def spec_for(tf, entry, read=read_file):
    """The spec an entry names: a path after the word "spec" in the entry, else the path on the `Spec:` line
    (or failing that the `Parent:` line) of a linked ticket doc. Paths are relative to the TASKS.md folder
    (fallback: the ticket doc's folder). Returns a Spec, or None when no spec is named.
    `read` (path -> text or None) reads ticket docs and specs; pass `git_reader(...)` to judge a staged or
    committed `TASKS.md` against the same version of its docs."""
    base = tf.config.docs_folder(os.path.dirname(tf.path))
    text = "\n".join(t for _, t in entry.lines)
    m = SPEC_IN_ENTRY_RE.search(text)
    path = os.path.normpath(os.path.join(base, m.group(1))) if m else None
    if path is None:
        for rel in TICK_RE.findall(text):
            if not rel.endswith(".md"):
                continue
            doc = os.path.join(base, rel)
            head = _read_head(doc, read)
            if head is None:
                continue
            for key in ("Spec:", "Parent:"):
                named = next((m for l in head if l.startswith(key) for m in [TICK_RE.search(l)] if m), None)
                if named:
                    cand = os.path.join(base, named.group(1))
                    if read(cand) is None:
                        cand = os.path.join(os.path.dirname(doc), named.group(1))
                    path = os.path.normpath(cand)
                    break
            if path:
                break
    if path is None:
        return None
    return spec_status(path, read, config=tf.config)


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


SPEC_MISSING, SPEC_NOT_FOUND, SPEC_NOT_GRILLED = "no spec", "not found", "not grilled"


@dataclass(frozen=True)
class SpecGate:
    """Why a spec does not allow `ready` or later: its kind and the reason as callers show it."""
    kind: str                       # SPEC_MISSING, SPEC_NOT_FOUND or SPEC_NOT_GRILLED
    reason: str


def spec_gate(tf, entry, read=read_file):
    """The one spec gate: a SpecGate when the spec of `entry` does not allow `ready` or later (it names no spec, the
    file is not found, or it is not grilled), or None when it is grilled or later. Paths are relative to the
    `TASKS.md` folder. Callers add their own wording and severity."""
    if entry.spec_ref is not None:
        return _spec_entry_gate(tf, entry.spec_ref, read)
    spec = spec_for(tf, entry, read)
    base = tf.config.docs_folder(os.path.dirname(tf.path))
    if spec is None:
        return SpecGate(SPEC_MISSING, "names no spec in the entry or its ticket doc; name one with (spec "
                                      "`docs/<file>.md`) in the entry or a `Spec:` line in the ticket doc")
    if not spec.found:
        return SpecGate(SPEC_NOT_FOUND, f"spec file {os.path.relpath(spec.path, base)} not found")
    if not spec.passes_gate:
        who = f"{' or '.join(tf.config.deciders) or '<decider>'} <YYYY-MM-DD>"
        passing = (f"`Status: grilled (<where>, {who})` (a /diagnosing-bugs diagnosis: "
                   f"`Status: diagnosed (<where>, {who})`)")
        status = (f"Status: {spec.word}, evidence missing" if spec.word in GATE_WORDS
                  else f"Status: {spec.word or 'missing'}")
        return SpecGate(SPEC_NOT_GRILLED, f"spec {os.path.relpath(spec.path, base)} is not grilled; it passes "
                                          f"with {passing}, one decider and one date ({status})")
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


def _spec_entry_gate(tf, spec_id, read):
    """The spec gate of a ticket naming its spec entry: that entry's `[spec: …]` marker decides; no document is
    opened."""
    spec = spec_entry(tf, spec_id, read)
    if spec is None:
        return SpecGate(SPEC_NOT_FOUND, f"spec entry {spec_id} not found")
    shape = _spec_shape("grilled", rules(tf.config))
    if spec.spec is None:
        return SpecGate(SPEC_NOT_GRILLED, f"spec entry {spec_id} carries no valid [spec: …] marker; it passes with "
                                          f"{shape}")
    if not spec.spec.passes_gate:
        return SpecGate(SPEC_NOT_GRILLED, f"spec entry {spec_id} is not grilled ([spec: {spec.spec.word}]); it "
                                          f"passes with {shape}")
    return None


BLOCKED_BY = "Blocked by"
BLOCKED_BY_RE = re.compile(rf"\b{BLOCKED_BY}:", re.IGNORECASE)
BLOCKED_BY_SEP_RE = re.compile(r"\s*(?:,\s*and\b|,|&|\band\b)\s*")    # "a, b & c", "a, b, and c"
IN_PROGRESS = "In progress"


def split_blocked_by(text):
    """(label match, [item]) of the `Blocked by:` list on one line, None without one: the rest of the line, split at
    commas, "&" and "and" ("a, b, and c" too); empty items are dropped."""
    m = BLOCKED_BY_RE.search(text)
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


def unfinished_blockers(tf, entry, read=read_file, copies=()):
    """Messages for every `Blocked by` item of `entry` that keeps it from starting: an open blocker that is not
    finished (blocker_finished), a missing blocker, an item that is no ID of the file, the entry itself. A done
    blocker counts as finished (the checker asks to remove it). For the spawn guard (W-68).
    `copies`: TasksFiles of the same file in other worktrees (W-106); an open or missing blocker that is finished
    or in the Done history of any of them counts as finished (a status only moves forward)."""
    if not blocked_by_items(entry):
        return []   # the common case: no Done history to read
    history = history_ids(tf.path, read, config=tf.config)
    finished_elsewhere = _CopyBlockers(copies, entry, read)
    return [edge.message for edge in _blocker_edges(tf, entry, history, _first_by_id(tf.entries))
            if edge.kind != "done" and not (edge.kind in ("open", "missing") and finished_elsewhere(edge.bid))]


class _CopyBlockers:
    """Whether a blocker of `entry` is finished (blocker_finished) or in the Done history of any of `copies`: each
    copy's IDs indexed once, its Done history read only when needed and once."""

    def __init__(self, copies, entry, read):
        self.entry, self.read = entry, read
        self.copies = [(copy, _first_by_id(copy.entries)) for copy in copies]
        self.histories = {}

    def __call__(self, bid):
        for copy, first in self.copies:
            blocker = first.get(bid)
            if blocker is not None:
                if blocker_finished(self.entry, blocker):
                    return True
                continue
            if copy.path not in self.histories:
                self.histories[copy.path] = history_ids(copy.path, self.read, config=copy.config)
            if bid in self.histories[copy.path]:
                return True
        return False


def _first_by_id(entries):
    """ID -> its first entry, in file order."""
    found = {}
    for e in entries:
        if e.id:
            found.setdefault(e.id, e)
    return found


def check_file(tf, read=read_file):
    problems = []

    def add(line, message, severity="error", group=None):
        problems.append(Problem(tf.path, line, severity, message, group))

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
                add(e.line, f"{total} Done entries (keep {MAX_DONE}); move the oldest to {DONE_HISTORY}")
        for no, text in e.lines:
            if len(text) > MAX_LINE:
                add(no, f"line has {len(text)} characters (limit {MAX_LINE}); move long material into a linked doc")
        for no, message in e.issues:
            add(no, f"{e.id}: {message}")
        if e.status and e.status.word in COMMIT_WORDS and e.status.commit is None and not is_done(e):
            add(e.status.line, f"{e.id}: '{e.status.word}' marker names no commit: write "
                               f"{rules(tf.config).shapes[e.status.word]} with the commit the review covered")
        if e.status and status_rank(e.status.word) >= status_rank("ready") and e.override is None:
            gate = spec_gate(tf, e, read)
            if gate:
                not_grilled = gate.kind == SPEC_NOT_GRILLED
                add(e.line, f"{e.id}: status '{e.status.word}' but {gate.reason}"
                            f"{'; awaiting review' if not_grilled else ''}", "warning",
                    group=gate.reason if not_grilled else None)
        if e.section == IN_PROGRESS and e.status is not None and e.route is None and e.bad_route is None:
            add(e.line, f"{e.id}: under {IN_PROGRESS} with a status marker but no route marker: write "
                        f"{ROUTE_SHAPES}", "warning")
        if e.done and e.section != DONE_SECTION:
            add(e.line, f"{e.id or 'entry'} is [x] outside Done (section {e.section or 'none'})")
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


def added_on_working_branch(checkout):
    """W-113: in a repository with a tracker folder, a commit in any other checkout may not add a task file or a Done
    history (ticket state lives only in the tracker folder); [Problem] per file staged as added in the folder
    `checkout` (a repository root). The task-file patterns come from the `tracker.toml` of the same folder in the
    tracker checkout, else from `checkout`'s own (Andreas 2026-12-14, review P3). None when the repository has no
    tracker folder, the commit is made in it, or neither config exists: nothing is judged here. Paths in the problems
    keep `checkout` as given (a symlink is not resolved). Raises ConfigError for an invalid config."""
    shown, root = os.path.abspath(checkout), os.path.realpath(checkout)
    top = find_up(root, ".git", os.path.exists)
    tracker = tracker_folder(top) if top else None
    if tracker is None or tracker == top:
        return None
    folder = next((f for f in (os.path.join(tracker, os.path.relpath(root, top)), root)
                   if os.path.isfile(os.path.join(f, CONFIG_FILE))), None)
    if folder is None:
        return None
    rows = load_config(folder).task_files
    task = shown_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "task.py"), root)
    names = git_lines(root, "diff", "--cached", "--name-only", "--relative", "--diff-filter=ACR", "-z")
    return [Problem(os.path.join(shown, name), 1, "error",
                    f"{name} added on a working branch; ticket state lives in the tracker folder "
                    f"{os.path.relpath(tracker, root)} and changes only through `{task}`. Way forward: "
                    f"git restore --staged {name}")
            for name in names if _task_file_for(name, rows)]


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
    existing entry without a valid marker in `HEAD` (new, old style or malformed) is judged as a move from nothing:
    it may start at `new`, `ready` or `merged` (HIGHEST_START), any higher word is a skip. Deleting a whole entry
    is allowed. In a repository with a tracker folder, a commit outside it may not add a task file or a Done
    history (W-113)."""
    config = load_config(root)
    problems = added_on_working_branch(config.root) or []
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
