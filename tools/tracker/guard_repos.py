"""Which repository, config and ticket entry the guard judges with (a module of guard.py).

Tracker folder (W-107): a repository with a worktree on branch `tracker` keeps its one ticket state there (found from
the git folders' HEAD files, no git run: tasklib.tracker_config); the spawn and merge checks read its task files and
Done histories, from any checkout.
Other repositories (W-125): a spawn (by its cwd) or merge (by its directory) inside another git repository whose top
level has a `tracker.toml` that loads as a valid config is judged with that repository's config (task files, prefixes,
deciders, name in the refusal), also when that repository's own guard runs in the session (both judge, the stricter one
wins). A submodule belongs to its superproject (its `tracker.toml` counts). A `Ticket: <project> <id>` line whose
project's source repository (the config's `local_paths` table) is such a repository is judged with that one's config
(of several the first with a valid config). A ticket is looked up as that repository's guard would: in the named
project, else in the project of the cwd. The guard's own repository and its worktrees, and repositories without a valid
config, are judged with the guard's own config.
Reads the file system only. Caches last for one hook call. tasklib is imported on first use (load_tasklib), so a call
that turns out to concern no ticket does not pay for it and passes even when tasklib is broken.
"""
import os
import re
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "guard.py")  # the script the hooks run, named in refusals
PATH_ROW_RE = re.compile(r"^\|\s*(?P<item>[^|]+?)\s*\|\s*`(?P<path>[^`]+)`\s*\|")
Reason = namedtuple("Reason", "root text")  # a deny reason and the repository root whose config judged it
# One ticket to look up: in the task files of `root`, in `project` (None: every project) or, with `of_cwd`, in the
# project of the directory the TicketFinder works for, under that root's config.
Lookup = namedtuple("Lookup", "root tid project of_cwd")
Wording = namedtuple("Wording", "label who marker_name")


def load_tasklib():
    """The sibling module tasklib, imported on first use (guard.topic has put this folder on the import path)."""
    import tasklib  # noqa: PLC0415
    return tasklib


_CONFIGS = {}


def config_of(root):
    """The Config of `root` (None: the nearest folder above this script with a `tracker.toml`), loaded once per
    hook call. Raises tasklib.ConfigError."""
    if root not in _CONFIGS:
        _CONFIGS[root] = load_tasklib().find_config(root, HERE)
    return _CONFIGS[root]


_TASKS_CONFIGS = {}


def tasks_config(root):
    """The config whose task files hold the ticket state of `root`'s repository: moved into its tracker folder when
    it has a worktree on branch `tracker` (tasklib.tracker_config, W-107; read without git), else that of `root`.
    Once per hook call."""
    if root not in _TASKS_CONFIGS:
        _TASKS_CONFIGS[root] = load_tasklib().tracker_config(config_of(root))
    return _TASKS_CONFIGS[root]


def repo_top(directory):
    """The top-level folder of the git repository holding `directory` (the nearest folder above with `.git`, a
    folder or a worktree's file), or None. Reads the file system only: no subprocess."""
    if not directory:
        return None
    return load_tasklib().find_up(os.path.realpath(directory), ".git", os.path.exists)


def repo_identity(top):
    """What the repository at `top` and its worktrees have in common: its common git folder. A `.git` file without a
    readable `gitdir:` line stands for itself."""
    folders = load_tasklib().git_folders(top)
    return folders[1] if folders else os.path.realpath(os.path.join(top, ".git"))


_OWN_IDENTITY = {}


def own_identity(root):
    """The repository identity of the guard's own repository (`root`, or the nearest tracker.toml folder above this
    script), computed once per hook call; None when there is none. Raises tasklib.ConfigError like `config_of`."""
    if root not in _OWN_IDENTITY:
        own_root = root or load_tasklib().find_root(HERE)
        if own_root is None:
            config_of(root)  # raises the "no tracker.toml" error
        top = repo_top(own_root)
        _OWN_IDENTITY[root] = None if top is None else repo_identity(top)
    return _OWN_IDENTITY[root]


_OWN_CONFIGS = {}


def has_own_config(top):
    """True when the repository at `top` has a `tracker.toml` at its top level that loads as a valid config."""
    if top not in _OWN_CONFIGS:
        tasklib = load_tasklib()
        ok = os.path.isfile(tasklib.config_path(top))
        if ok:
            try:
                tasklib.load_config(top)
            except tasklib.ConfigError:
                ok = False
        _OWN_CONFIGS[top] = ok
    return _OWN_CONFIGS[top]


def is_submodule(top):
    """True when `top/.git` is a file pointing into a superproject's `.git/modules/`."""
    folders = None if os.path.isdir(os.path.join(top, ".git")) else load_tasklib().git_folders(top)
    return folders is not None and "/modules/" in folders[0].replace(os.sep, "/")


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


def judging_root(root, directory):
    """The repository root to judge `directory` with: the top level of another git repository with a valid
    `tracker.toml` holding it (configured_top), so its config, task file and deciders judge; for the guard's own
    repository (and its worktrees) and every other directory `root` (as in Event.root, also None; no config of it is
    loaded here)."""
    top = configured_top(directory)
    if top is None:
        return root
    own = own_identity(root)
    return root if own is not None and repo_identity(top) == own else top


def wording(root):
    """How messages name this guard and the deciders, from the config of `root`: label `<name> guard (<path of
    guard.py>)`, who ("Andreas", "Andreas or Thomas") and the decider in a marker. Raises tasklib.ConfigError like
    `config_of`."""
    tasklib, config = load_tasklib(), config_of(root)
    rules = tasklib.rules(config)
    return Wording(f"{config.name} guard ({tasklib.shown_path(GUARD, config.root)})", rules.who, rules.marker_name)


def linked_worktree_identity(directory):
    """The common git folder of the linked worktree holding `directory`, or None when it lies in none (a main
    checkout, a submodule checkout or no repository)."""
    top = repo_top(directory)
    folders = load_tasklib().git_folders(top) if top else None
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
        table = load_tasklib().read_file(os.path.join(config.root, config.local_paths)) if config.local_paths else None
        _LOCAL_PATH_ROWS[config.root] = [
            (re.sub(r"\s*\(.*\)$", "", m.group("item")), os.path.realpath(m.group("path")))
            for m in map(PATH_ROW_RE.match, (table or "").splitlines()) if m]
    return _LOCAL_PATH_ROWS[config.root]


def project_judging_root(config, root, project):
    """The repository root to judge a `Ticket: <project> …` line with (see judging_root): the first source repository
    of `project` in the `local_paths` table with a valid `tracker.toml`, else `root`."""
    judges = (judging_root(root, path) for name, path in local_path_rows(config) if name == project)
    return next((judge for judge in judges if judge != root), root)


def ticket_lookup(root, judge, named, tid):
    """The Lookup of the ticket `tid` (`named`: the project named with it, or None) seen in a directory judged with
    `judge` (judging_root; `root` as in Event.root): without a project, in the project of the directory under
    `judge`'s config; with one, under `judge` when the directory lies in another repository, else under the root that
    judges the project's source repository (project_judging_root)."""
    if named is None:
        return Lookup(judge, tid, None, True)
    if judge != root:  # the directory is another repository's checkout: the project is looked up there
        return Lookup(judge, tid, named, False)
    return Lookup(project_judging_root(config_of(judge), root, named), tid, named, False)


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

    def find(self, lookup):
        """(TasksFile, Entry) of `lookup` in the task files of its repository (tasks_config), or None. Raises
        tasklib.AmbiguousEntry."""
        return load_tasklib().find_entry(tasks_config(lookup.root), lookup.tid, self.project(lookup), self.parsed)
