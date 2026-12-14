#!/usr/bin/env python3
"""Close a task and stage only its own lines in a shared task file (W-87).

Usage:
    task.py [--root <repo>] [--project <name>] close <id> "<outcome>" [--also <id> "<outcome>"]...
    task.py [--root <repo>] [--project <name>] stage <id>...

close  turns each named entry into `- [x] <id> <title> — done <today> — <outcome>` (a trailing `— started <date>`
       dropped, indented lines kept) at the top of Done, moves the Done entries beyond the last 10 to the top of the
       `TASKS_Done.md` beside it, takes the closed IDs out of the `Blocked by` lists of the file's open entries (the
       rest joined by ", "; an emptied list dropped from its separator on, an indented line holding only it dropped;
       Done entries untouched; W-99), then stages like `stage` the closed and the cleared entries. A cleared entry is
       staged whole, another session's uncommitted line in it too. It reads each file once, refuses when one changed
       before it writes, writes `TASKS_Done.md` before `TASKS.md` and replaces each file atomically.
stage  stages only the named entries (title line and indented lines) and the finished overflow moves of their task
       files: the staged version is the index version (a file not in the index: its headings) with these entries
       placed as in the working file. Other sessions' uncommitted lines outside these entries stay unstaged. An ID
       with several entries in its file is refused. The working files are not touched.

Every check runs before the first write: a refusal leaves the working files and the index unchanged.
The repository is `--root`, else the nearest folder with a `tracker.toml` from the current folder upward, else the
one this script lives in. `--project` picks the project file of a `*` row (`projects/*/TASKS.md`) for an ID that
several projects carry.
Exit codes: 0 done; 1 refused, one line `task: <reason>` and nothing changed; 2 wrong usage; 3 `close` wrote the
files but git could not stage them (one line naming the `stage` command to run).
"""
import argparse
import datetime
import os
import re
import shlex
import sys
from dataclasses import dataclass, field
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tasklib  # noqa: E402
from hookfiles import write_atomic  # noqa: E402
from tasklib import DONE_HISTORY, DONE_SECTION, MAX_DONE, MAX_LINE, parse_tasks, read_file  # noqa: E402

STARTED_RE = re.compile(r"\s+—\s+started\s+\d{4}-\d{2}-\d{2}\s*$")
HISTORY_INTRO = ("Done entries moved out of `TASKS.md` once it holds more than 10, newest first (W-56). History only: "
                 "read it when\nneeded, not at session start.\n")


class Refusal(Exception):
    """A reason to refuse; nothing has been changed yet."""


class NotStaged(Exception):
    """The index write failed after `close` wrote the working files (exit code 3)."""


def one_line(text):
    return " ".join(text.split())


@dataclass
class FileChange:
    """The new working texts of one task file and its Done history, with the texts they were built from."""
    path: str
    history_path: str
    read: str
    history_read: Optional[str]
    text: str
    history: Optional[str]          # None: the history stays as it is
    closed: list = field(default_factory=list)      # the IDs closed, in order
    cleared: list = field(default_factory=list)     # open entries whose `Blocked by` lost a closed ID (W-99)
    messages: list = field(default_factory=list)


@dataclass
class IndexWrite:
    path: str
    text: str
    mode: Optional[str]             # the index's file mode; None: not in the index yet
    blob: Optional[str] = None      # the text's blob, set by Index.prepare


# --- line blocks -------------------------------------------------------------------------------------------------

def lines_of(text):
    lines = (text or "").splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    return lines


def entries_of(path, lines, config):
    return parse_tasks(path, "".join(lines), config=config).entries


def take_block(lines, entry):
    """Remove an entry's title line and indented lines from `lines`; returns them. Take several blocks of one parse
    from the last to the first."""
    start, end = entry.lines[0][0] - 1, entry.lines[-1][0]
    block = lines[start:end]
    del lines[start:end]
    return block


def block_end(entry):
    """Index into the lines right after an entry's block."""
    return entry.lines[-1][0]


def section_start(lines, section):
    """Index right after the `## <section>` heading; for section "" (a file without headings, the Done history) the
    index of the first entry, else the end of the text."""
    if section:
        for i, line in enumerate(lines):
            m = tasklib.SECTION_RE.match(line.rstrip("\n"))
            if m and m.group("name") == section:
                return i + 1
        raise Refusal(f"no section '## {section}'")
    return next((i for i, line in enumerate(lines) if tasklib.ENTRY_RE.match(line.rstrip("\n"))), len(lines))


# --- close -------------------------------------------------------------------------------------------------------

def done_line(title_line, outcome):
    """The done line of an entry's title line."""
    rest = STARTED_RE.sub("", tasklib.ENTRY_RE.match(title_line.rstrip("\n")).group("rest"))
    return f"- [x] {rest} — done {datetime.date.today().isoformat()} — {outcome}\n"


def new_history(config, path):
    """The text of a Done history that does not exist yet: heading with the project (or repository) name, intro."""
    folder = os.path.dirname(os.path.abspath(path))
    name = config.name if folder == os.path.abspath(config.root) else os.path.basename(folder)
    return f"# Done history — {name}\n\n{HISTORY_INTRO}\n"


def close_file(config, tasks_file, text, closes):
    """The FileChange of one task file (parsed from `text`, its one read) for `closes` [(id, outcome)] in order."""
    path = tasks_file.path
    shown = tasklib.shown_path(path, config.root)
    if len(closes) > MAX_DONE:
        raise Refusal(f"{len(closes)} entries of {shown} in one close; Done keeps {MAX_DONE}: close at most "
                      f"{MAX_DONE} at once")
    history_path = tasklib.done_history_path(path)
    change = FileChange(path, history_path, text, read_file(history_path), "", None)
    lines = lines_of(text)
    by_id = {}
    for e in tasks_file.entries:
        by_id.setdefault(e.id, []).append(e)
    closing = []
    for tid, outcome in closes:
        found = by_id.get(tid, [])
        if len(found) != 1:
            raise Refusal(f"{tid}: {'no entry' if not found else 'several entries'} in {shown}")
        entry = found[0]
        if tasklib.is_done(entry):
            raise Refusal(f"{tid} is already done ({shown}:{entry.line})")
        head = done_line(entry.lines[0][1], outcome)
        if len(head) - 1 > MAX_LINE:
            raise Refusal(f"{tid}: the done line has {len(head) - 1} characters (limit {MAX_LINE}); "
                          f"shorten the outcome")
        closing.append((entry, head))
        change.closed.append(tid)
        change.messages.append(f"closed {tid} in {shown}")
    blocks = {e.id: take_block(lines, e) for e, _ in sorted(closing, key=lambda c: c[0].line, reverse=True)}
    top = section_start(lines, DONE_SECTION)
    lines[top:top] = [line for e, head in closing for line in [head] + blocks[e.id][1:]]
    overflow = [e for e in entries_of(path, lines, config) if e.section == DONE_SECTION][MAX_DONE:]
    taken = [take_block(lines, e) for e in reversed(overflow)]     # last first, so earlier line numbers hold
    moved = [line for block in reversed(taken) for line in block]
    clear_blocked_by(config, path, lines, change)
    change.text = "".join(lines)
    if overflow:
        history = lines_of(change.history_read or new_history(config, path))
        top = section_start(history, "")
        history[top:top] = moved
        change.history = "".join(history)
        change.messages += [f"moved {e.id} to {DONE_HISTORY}" for e in overflow]
    return change


# The separator left in front of a `Blocked by:` list that is dropped whole: a dash, ";", ",", ":" or a spaced "-".
TRAILING_SEP_RE = re.compile(r"(?:\s*[—–;,:]|\s+-)?\s*$")


def cleared_line(text, closed):
    """`text` (one line, no newline) with the IDs `closed` taken out of its `Blocked by:` list; None: unchanged."""
    split = tasklib.split_blocked_by(text)
    if not split:
        return None
    m, items = split
    keep = [i for i in items if i not in closed]
    if len(keep) == len(items):
        return None
    if keep:
        return f"{text[:m.end()]} {', '.join(keep)}"
    return TRAILING_SEP_RE.sub("", text[:m.start()])


def clear_blocked_by(config, path, lines, change):
    """Take the IDs `change.closed` out of the `Blocked by` lists of the open entries in `lines` (W-99)."""
    closed = set(change.closed)
    cleared_from = {tid: {} for tid in change.closed}   # closed ID -> entry IDs whose list held it (ordered dict)
    edits = {}                                          # line number -> new text ("": an indented line, dropped)
    for entry in entries_of(path, lines, config):
        if tasklib.is_done(entry):
            continue
        for no, item in tasklib.blocked_by_items(entry):
            if item in closed:
                cleared_from[item][entry.id] = None
                edits[no] = cleared_line(lines[no - 1].rstrip("\n"), closed)
    for no in sorted(edits, reverse=True):              # last first, so a dropped line keeps the others' numbers
        if edits[no]:
            lines[no - 1] = edits[no] + "\n"
        else:
            del lines[no - 1]
    entries = {}
    for tid, ids in cleared_from.items():
        if ids:
            change.messages.append(f"cleared {tid} from Blocked by of {', '.join(ids)}")
            entries.update(ids)
    change.cleared = list(entries)


def plan_close(config, files, closes, project):
    """[FileChange] of the closes, grouped by task file."""
    ids = [tid for tid, _ in closes]
    repeated = sorted({tid for tid in ids if ids.count(tid) > 1})
    if repeated:
        raise Refusal(f"{', '.join(repeated)} named more than once")
    groups = {}
    for tid, outcome in closes:
        groups.setdefault(files.lookup(tid, project).path, []).append((tid, outcome))
    return [close_file(config, files.parsed[path], files.texts[path], items) for path, items in groups.items()]


def write_changes(config, changes):
    """Write the changes: every file re-read first and refused when it changed since it was read; each history before
    its task file."""
    for c in changes:
        for path, read in ((c.path, c.read), (c.history_path, c.history_read)):
            if read_file(path) != read:
                raise Refusal(f"{tasklib.shown_path(path, config.root)} changed while closing; run again")
    for c in changes:
        if c.history is not None:
            write_atomic(c.history_path, c.history)
        write_atomic(c.path, c.text)


# --- stage -------------------------------------------------------------------------------------------------------

class Index:
    """The git index of the repository that holds the config's root."""

    def __init__(self, config):
        top = tasklib.git(config.root, "rev-parse", "--show-toplevel", text=True)
        if top.returncode != 0:
            raise Refusal(f"{config.root} is not inside a git repository")
        self.config, self.top = config, os.path.realpath(top.stdout.strip())
        self.read = tasklib.git_reader(config.root)

    def rel(self, path):
        return os.path.relpath(os.path.realpath(path), self.top).replace(os.sep, "/")

    def mode(self, path):
        listed = tasklib.git(self.top, "ls-files", "-s", "--", self.rel(path), text=True)
        return listed.stdout.split()[0] if listed.returncode == 0 and listed.stdout.strip() else None

    def prepare(self, writes):
        """Store each write's text as a blob (changes no file and not the index) and check that the index is not
        locked: the checks of a later `write_all`, run before the first write."""
        for item in writes:
            blob = tasklib.git(self.top, "hash-object", "-w", "--stdin", input=item.text.encode("utf-8"))
            if blob.returncode != 0:
                raise Refusal(f"git hash-object failed: {one_line(blob.stderr.decode('utf-8', 'replace'))}")
            item.blob = blob.stdout.decode().strip()
        lock = tasklib.git(self.top, "rev-parse", "--path-format=absolute", "--git-path", "index.lock", text=True)
        if lock.returncode == 0 and os.path.exists(lock.stdout.strip()):
            raise Refusal(f"the git index is locked ({lock.stdout.strip()}); another git command is running or "
                          f"crashed")

    def write_all(self, writes):
        """Stage every prepared write in one `git update-index` call: all of them or none."""
        info = "".join(f"{item.mode or '100644'} {item.blob}\t{self.rel(item.path)}\n" for item in writes)
        done = tasklib.git(self.top, "update-index", "--add", "--index-info", text=True, input=info)
        if done.returncode != 0:
            raise NotStaged(f"git update-index failed: {one_line(done.stderr)}")


def without_entries(path, text, config):
    """`text` with every entry removed: the base of a file not yet in the index (its headings and intro)."""
    lines = lines_of(text)
    for e in reversed(entries_of(path, lines, config)):
        take_block(lines, e)
    return "".join(lines)


def place(config, path, base, working, ids, moved_out=()):
    """`base` (index text) with the entries `moved_out` removed and the entries `ids` placed as in `working`: in
    their working section after the nearest entry before them there that the base also has, else at the section's
    start."""
    lines = lines_of(base)

    def remove(tid):
        for e in reversed([e for e in entries_of(path, lines, config) if e.id == tid]):
            take_block(lines, e)

    for tid in moved_out:
        remove(tid)
    w_lines = lines_of(working)
    w_entries = entries_of(path, w_lines, config)
    for entry in sorted((e for e in w_entries if e.id in ids), key=lambda e: e.line):
        remove(entry.id)
        here = {e.id: e for e in entries_of(path, lines, config) if e.section == entry.section}
        before = [e for e in w_entries if e.section == entry.section and e.line < entry.line and e.id in here]
        at = block_end(here[before[-1].id]) if before else section_start(lines, entry.section)
        lines[at:at] = w_lines[entry.lines[0][0] - 1:block_end(entry)]
    return "".join(lines)


def plan_stage(config, index, path, ids, working, history_working):
    """([IndexWrite], messages) that stage the entries `ids` of one task file, given its working texts, and the
    finished overflow moves into its Done history."""
    shown = tasklib.shown_path(path, config.root)
    base = index.read(path)
    if base is None:
        base = without_entries(path, working, config)
    w_list = [e.id for e in parse_tasks(path, working, config=config).entries]
    w_ids = set(w_list)
    for tid in ids:
        if tid not in w_ids:
            raise Refusal(f"{tid}: no entry in {shown}")
        if w_list.count(tid) > 1:      # `place` places one entry per ID (W-99 review P3)
            raise Refusal(f"{tid}: several entries in {shown}; give each its own ID first")
    history_path = tasklib.done_history_path(path)
    h_ids = {e.id for e in parse_tasks(history_path, history_working or "", config=config).entries}
    moved = [e.id for e in parse_tasks(path, base, config=config).entries
             if e.section == DONE_SECTION and e.id not in w_ids and e.id in h_ids]
    writes, messages = [], []
    if moved:
        h_base = index.read(history_path)
        if h_base is None:
            h_base = without_entries(history_path, history_working, config)
        writes.append(IndexWrite(history_path, place(config, history_path, h_base, history_working, set(moved)),
                                 index.mode(history_path)))
        messages += [f"staged the move of {tid} to {DONE_HISTORY}" for tid in moved]
    writes.append(IndexWrite(path, place(config, path, base, working, set(ids), moved), index.mode(path)))
    messages += [f"staged {tid} in {shown}" for tid in ids]
    return writes, messages


class TaskFiles:
    """The repository's task files, each read and parsed once."""

    def __init__(self, config):
        self.config = config
        self.texts = {path: read_file(path) for path in tasklib.tasks_files(config)}
        self.parsed = {path: parse_tasks(path, text or "", config=config) for path, text in self.texts.items()}

    def lookup(self, tid, project):
        """The TasksFile that holds the entry `tid`."""
        try:
            found = tasklib.find_entry(self.config, tid, project, self.parsed)
        except tasklib.AmbiguousEntry as e:
            raise Refusal(f"{e}; pass --project") from None
        if found is None or found[0].path not in self.texts:
            where = f"project {project}" if project else f"the task files of {self.config.name}"
            raise Refusal(f"{tid}: no entry in {where}")
        return found[0]

    def group(self, ids, project):
        """path -> [id] of the IDs, without repeats."""
        groups = {}
        for tid in dict.fromkeys(ids):
            groups.setdefault(self.lookup(tid, project).path, []).append(tid)
        return groups


# --- commands ----------------------------------------------------------------------------------------------------

def close(config, closes, project, options=""):
    """Close and stage; every check (including the staging's) runs before the first write. Returns messages.
    `options`: the command line's `--root`/`--project`, repeated in the `stage` command a failed index write names."""
    changes = plan_close(config, TaskFiles(config), closes, project)
    index = Index(config)
    writes, messages = [], []
    for c in changes:
        history = c.history if c.history is not None else c.history_read
        w, m = plan_stage(config, index, c.path, c.closed + c.cleared, c.text, history)
        writes += w
        messages += c.messages + m
    index.prepare(writes)
    write_changes(config, changes)
    try:
        index.write_all(writes)
    except NotStaged as e:
        ids = " ".join(tid for c in changes for tid in c.closed + c.cleared)
        raise NotStaged(f"{e}; the files are written but not staged: run `task.py {options}stage {ids}`") from None
    return messages


def stage(config, ids, project):
    files = TaskFiles(config)
    index = Index(config)
    writes, messages = [], []
    for path, items in files.group(ids, project).items():
        w, m = plan_stage(config, index, path, items, files.texts[path],
                          read_file(tasklib.done_history_path(path)))
        writes += w
        messages += m
    index.prepare(writes)
    try:
        index.write_all(writes)
    except NotStaged as e:
        raise Refusal(str(e)) from None     # stage writes no working file: nothing changed
    return messages


def default_root():
    return (tasklib.find_root(os.getcwd())
            or tasklib.find_root(os.path.dirname(os.path.abspath(__file__))))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="task.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--root")
    parser.add_argument("--project")
    sub = parser.add_subparsers(dest="command", required=True)
    p_close = sub.add_parser("close")
    p_close.add_argument("id")
    p_close.add_argument("outcome")
    p_close.add_argument("--also", nargs=2, action="append", default=[], metavar=("ID", "OUTCOME"))
    p_stage = sub.add_parser("stage")
    p_stage.add_argument("ids", nargs="+")
    args = parser.parse_args(argv)
    if args.project is not None:
        args.project = args.project.strip("/")     # `projects/p/` typed as `p/`
    try:
        root = args.root or default_root()
        if root is None:
            raise Refusal(f"no {tasklib.CONFIG_FILE} above {os.getcwd()}; pass --root")
        try:
            config = tasklib.load_config(root)
        except tasklib.ConfigError as e:
            raise Refusal(str(e)) from None
        if args.command == "close":
            closes = [(args.id, args.outcome)] + [tuple(a) for a in args.also]
            for tid, outcome in closes:
                if not outcome.strip() or "\n" in outcome:
                    raise Refusal(f"{tid}: the outcome must be one non-empty line")
            options = "".join(f"--{name} {shlex.quote(value)} " for name, value in
                              (("root", args.root), ("project", args.project)) if value)
            messages = close(config, closes, args.project, options)
        else:
            messages = stage(config, args.ids, args.project)
    except Refusal as e:
        print(f"task: {e}", file=sys.stderr)
        return 1
    except NotStaged as e:
        print(f"task: {e}", file=sys.stderr)
        return 3
    for m in messages:
        print(m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
