#!/usr/bin/env python3
"""Change ticket entries of a repository's task files: the one way agents change ticket state (W-87, W-110).

Usage:
    task.py [--root <repo>] [--project <name>] <command> ...
    add <prefix> "<text>" [--section <name>] [--line "<text>"]...   new entry `- [ ] <next ID> <text>` at the end of
                    a section (default Open); the next ID follows the highest of the file and its Done history
    status <id> <word> [<evidence>...]      set `[status: <word> <evidence>]` (replaced in place, else right after
                    the title)
    spec <id> <word> [<evidence>...] [--doc <spec>]   set a spec entry's `[spec: <word> <evidence>]` (W-112);
                    grilled, specced and ticketed need `--doc`: the spec (path from the root of the checkout task.py
                    is run from), a path the entry shows, whose grilling records must hold there
                    (grilling.check_spec), else it is refused
    claim <id> [--route /implement|/implement-spec]   move an open entry to the end of In progress with
                    ` — started <today>`, its done blockers taken out of `Blocked by`; a spec ticket (status marker)
                    needs its route, a plain task takes none
    line <id> "<text>"                      append an indented line; a `Next:` line replaces the entry's old one
    block <id> <blocker>...                 add to the entry's `Blocked by:` list (or start one)
    unblock <id> <blocker>...               take out of it (an emptied list dropped)
    move <id> <section>                     move an open entry to the end of a section (Blocked and back; into In
                    progress only an entry claimed before; Done only through close)
    close <id> "<outcome>" [--also <id> "<outcome>"]...
    stage <id>...                           (no tracker folder only)

close  turns each named entry into `- [x] <id> <title> — done <today> — <outcome>` (a trailing `— started <date>`
       dropped, indented lines kept) at the top of Done, moves the Done entries beyond the last 10 to the top of the
       `TASKS_Done.md` beside it, takes the closed IDs out of the `Blocked by` lists of the file's open entries (the
       rest joined by ", "; an emptied list dropped from its separator on, an indented line holding only it dropped;
       Done entries untouched; W-99). It reads each file once, refuses when one changed before it writes, writes
       `TASKS_Done.md` before `TASKS.md` and replaces each file atomically.
stage  stages only the named entries (title line and indented lines) and the finished overflow moves of their task
       files: the staged version is the index version (a file not in the index: its headings) with these entries
       placed as in the working file. Other sessions' uncommitted lines outside these entries stay unstaged. An ID
       with several entries in its file is refused. The working files are not touched.

Every change keeps today's checker rules: it is refused when it brings in a problem the pre-commit check refuses
(tasklib.check_change: forward-only status, claim and close rules, line length, IDs); problems the file had before
do not refuse it. Every check runs before the first write: a refusal leaves the files, the index and the branch
unchanged. A second task.py waits for the first (a lock in the checkout's git folder, LOCK_WAIT seconds).

Tracker folder (W-107, W-110): when the repository has a worktree on branch `tracker`, every command works on the
task files of that folder, from any checkout, and commits its change there at once (one commit per change); it
refuses while the folder holds uncommitted edits (a person's hand edits) and names each file and its lines; `stage`
is refused there. A repository with a branch `tracker` (local, or on a remote in a fresh clone) but no checkout of it
gets the folder `<main checkout>-tracker` first. Without such a branch the commands write the checkout's task files
and stage only the entries they touched, as `stage` does (a cleared entry of `close` staged whole, another session's
uncommitted line in it too); the commit stays the agent's step.

The tracker branch is synced with its remote (its upstream, else `origin`, which the first push makes its upstream;
none: no sync) under the lock (W-111): before the change task.py fetches it and rebases the local commits onto it, so
the change is made on the newest state (also when the command is then refused); after the commit it pushes, and when
the push fails and the remote moved on it rebases and pushes once more. Fetch and push never prompt and share
SYNC_WAIT seconds. An unreachable remote leaves the commit local with a `note:` line; the next change pushes it too. A
rebase conflict is aborted, so the folder stays clean: before the change the command is refused, naming the git
commands that resolve it; after the commit a `note:` line names them and the change stays committed locally.

The repository is `--root`, else the nearest folder with a `tracker.toml` from the current folder upward, else the
one this script lives in. `--project` picks the project file of a `*` row (`projects/*/TASKS.md`) for an ID that
several projects carry, and the file `add` writes to.
Exit codes: 0 done; 1 refused, one line `task: <reason>` and nothing changed; 2 wrong usage; 3 the files were
written but git could not stage them (one line naming the `stage` command to run).
"""
import argparse
import collections
import contextlib
import datetime
import os
import re
import shlex
import sys
import time
from dataclasses import dataclass, field
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tasklib  # noqa: E402
from hookfiles import write_atomic  # noqa: E402
from tasklib import DONE_HISTORY, DONE_SECTION, MAX_DONE, MAX_LINE, parse_tasks, read_file  # noqa: E402

STARTED_RE = re.compile(r"\s+—\s+started\s+\d{4}-\d{2}-\d{2}\s*$")
HISTORY_INTRO = ("Done entries moved out of `TASKS.md` once it holds more than 10, newest first (W-56). History only: "
                 "read it when\nneeded, not at session start.\n")


LOCK_FILE = "task.lock"      # in the git folder of the checkout task.py writes in, so no checkout shows it
LOCK_WAIT = 30               # seconds task.py waits for another task.py to finish before it gives up (W-110)


class Refusal(Exception):
    """A reason to refuse; nothing has been changed yet."""


class NotStaged(Exception):
    """The index write failed after `close` wrote the working files (exit code 3)."""


one_line = tasklib.one_line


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
    edited: list = field(default_factory=list)      # the IDs another command changed or added
    messages: list = field(default_factory=list)

    @property
    def touched(self):
        """The IDs whose entries this change touches: the ones `stage` stages in a checkout's task file."""
        return list(dict.fromkeys(self.closed + self.cleared + self.edited))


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


def drop_from_blocked_by(lines, line_numbers, ids):
    """Take `ids` out of the `Blocked by:` lists on `line_numbers` of `lines` (cleared_line); a line left empty is
    dropped. Last line first, so the others keep their numbers."""
    for no in sorted(set(line_numbers), reverse=True):
        cleared = cleared_line(lines[no - 1].rstrip("\n"), ids)
        if cleared:
            lines[no - 1] = cleared + "\n"
        else:
            del lines[no - 1]


def clear_blocked_by(config, path, lines, change):
    """Take the IDs `change.closed` out of the `Blocked by` lists of the open entries in `lines` (W-99)."""
    closed = set(change.closed)
    cleared_from = {tid: {} for tid in change.closed}   # closed ID -> entry IDs whose list held it (ordered dict)
    edits = []                                          # line numbers of lists that hold a closed ID
    for entry in entries_of(path, lines, config):
        if tasklib.is_done(entry):
            continue
        for no, item in tasklib.blocked_by_items(entry):
            if item in closed:
                cleared_from[item][entry.id] = None
                edits.append(no)
    drop_from_blocked_by(lines, edits, closed)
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


def section_end(config, path, lines, section):
    """Index right after the last entry of `section` in `lines`, else right after its heading."""
    in_section = [e for e in entries_of(path, lines, config) if e.section == section]
    return block_end(in_section[-1]) if in_section else section_start(lines, section)


def move_entry(config, path, lines, tid, section):
    """Move the entry `tid` of `lines` (parsed afresh) to the end of `section`."""
    entry = next(e for e in entries_of(path, lines, config) if e.id == tid)
    block = take_block(lines, entry)
    at = section_end(config, path, lines, section)
    lines[at:at] = block


def claim(config, tid, route, project):
    """Move an open entry to the end of In progress with ` — started <today>`, its done blockers taken out of its
    `Blocked by` (claim rule) and, for a spec ticket, its route marker."""
    def edit(lines, entry, tf):
        shown = f"{config.shown(tf.path)}:{entry.line}"
        if tasklib.is_done(entry):
            raise Refusal(f"{tid} is done ({shown})")
        if entry.section == tasklib.IN_PROGRESS:
            raise Refusal(f"{tid} is already In progress ({shown})")
        if entry.status is not None and route is None:
            raise Refusal(f"{tid} is a spec ticket: it needs --route {' or '.join(tasklib.ROUTES)}")
        if entry.status is None and route is not None:
            raise Refusal(f"{tid} is a plain task (no status marker): a plain task carries no route")
        if route is not None and route not in tasklib.ROUTES:
            raise Refusal(f"unknown route '{route}': use {' or '.join(tasklib.ROUTES)}")
        done = tasklib.done_blockers(tf, entry)
        drop_from_blocked_by(lines, [no for no, item in tasklib.blocked_by_items(entry) if item in done], done)
        title = lines[entry.line - 1].rstrip("\n")
        if route is not None:
            title = set_marker(title, "route", f"[route: {route}]", after="status")
        if not STARTED_RE.search(title):
            title += f" — started {datetime.date.today().isoformat()}"
        lines[entry.line - 1] = title + "\n"
        move_entry(config, tf.path, lines, tid, tasklib.IN_PROGRESS)

    change = edit_entry(config, TaskFiles(config), tid, project, edit, f"claimed {tid}")
    return apply(config, [change], f"claim {tid}")


NEXT = "Next:"


def one_line_text(text, what):
    """`text` stripped; refused when it is empty or holds a line break."""
    if not text.strip() or "\n" in text or "\r" in text:
        raise Refusal(f"{what} must be one non-empty line")
    return text.strip()


def add_line(config, tid, text, project):
    """Append `  <text>` to the entry; a `Next:` line replaces the entry's earlier `Next:` lines (one per entry)."""
    text = one_line_text(text, "the line")

    def edit(lines, entry, tf):
        at = block_end(entry)
        if text.startswith(NEXT):
            for no, old in reversed(entry.lines[1:]):
                if old.strip().startswith(NEXT):
                    del lines[no - 1]
                    at -= 1
        lines[at:at] = [f"  {text}\n"]

    change = edit_entry(config, TaskFiles(config), tid, project, edit, f"added a line to {tid}")
    return apply(config, [change], f"line {tid}")


def block(config, tid, blockers, project):
    """Add `blockers` to the entry's first `Blocked by:` list, or start one on a new indented line."""
    def edit(lines, entry, tf):
        listed = [item for _, item in tasklib.blocked_by_items(entry)]
        again = [b for b in blockers if b in listed]
        if again:
            raise Refusal(f"{tid} is already blocked by {', '.join(again)}")
        new = list(dict.fromkeys(blockers))
        for no, text in entry.lines:
            if tasklib.split_blocked_by(text):
                lines[no - 1] = f"{text.rstrip()}, {', '.join(new)}\n"
                return
        at = block_end(entry)
        lines[at:at] = [f"  {tasklib.BLOCKED_BY}: {', '.join(new)}\n"]

    change = edit_entry(config, TaskFiles(config), tid, project, edit, f"{tid} blocked by {', '.join(blockers)}")
    return apply(config, [change], f"block {tid}")


def unblock(config, tid, blockers, project):
    """Take `blockers` out of the entry's `Blocked by:` lists (an emptied list dropped, as `close` does)."""
    def edit(lines, entry, tf):
        listed = [item for _, item in tasklib.blocked_by_items(entry)]
        missing = [b for b in blockers if b not in listed]
        if missing:
            raise Refusal(f"{tid} is not blocked by {', '.join(missing)}")
        drop_from_blocked_by(lines, [no for no, item in tasklib.blocked_by_items(entry) if item in blockers],
                             set(blockers))

    change = edit_entry(config, TaskFiles(config), tid, project, edit, f"{tid} no longer blocked by "
                                                                       f"{', '.join(blockers)}")
    return apply(config, [change], f"unblock {tid}")


def move(config, tid, section, project):
    """Move an open entry to the end of another section: Blocked with its question, back to In progress or Open.
    Into In progress only an entry claimed before (it carries ` — started <date>`); Done only through `close`."""
    if section == tasklib.DONE_SECTION:
        raise Refusal(f"an entry reaches {tasklib.DONE_SECTION} only through `task.py close`")

    def edit(lines, entry, tf):
        if tasklib.is_done(entry):
            raise Refusal(f"{tid} is done ({config.shown(tf.path)}:{entry.line})")
        if section == tasklib.IN_PROGRESS and not STARTED_RE.search(entry.lines[0][1]):
            raise Refusal(f"{tid} was never claimed: use `task.py claim {tid}`")
        if entry.section == section:
            raise Refusal(f"{tid} is already under {section}")
        section_start(lines, section)       # refuses an unknown section
        move_entry(config, tf.path, lines, tid, section)

    change = edit_entry(config, TaskFiles(config), tid, project, edit, f"moved {tid} to {section}")
    return apply(config, [change], f"move {tid}")


def add(config, prefix, text, section, extra, project):
    """Add `- [ ] <next ID> <text>` with the indented lines `extra` at the end of `section` of the task file of
    `prefix` (a `*` row: the file of `project`). The next ID follows the highest of the file and its Done history."""
    if section == tasklib.DONE_SECTION:
        raise Refusal(f"a new entry cannot start under {tasklib.DONE_SECTION}: add it, then `task.py close` it")
    if section == tasklib.IN_PROGRESS:
        raise Refusal(f"a new entry cannot start under {tasklib.IN_PROGRESS}: add it, then `task.py claim` it")
    text = one_line_text(text, "the entry text")
    extra = [one_line_text(line, "a line") for line in extra]
    rows = [row for row in config.task_files if row.prefix == prefix]
    if not rows:
        raise Refusal(f"no task file of {config.name} carries the prefix {prefix} (prefixes: "
                      f"{', '.join(config.prefixes)})")
    row = rows[0]
    if row.around_star is not None and not project:
        raise Refusal(f"{prefix} IDs live in one file per folder ({row.pattern}): pass --project")
    path = row.path_of(config.root, project) if row.around_star is not None else row.paths(config.root)[0]
    text_read = read_file(path)
    if text_read is None:
        raise Refusal(f"no task file {config.shown(path)}")
    history_path = tasklib.done_history_path(path)
    history_read = read_file(history_path)
    ids = [e.id for e in parse_tasks(path, text_read, config=config).entries]
    ids += [e.id for e in parse_tasks(history_path, history_read or "", config=config).entries]
    numbers = [int(i[len(prefix):]) for i in ids if i.startswith(prefix) and i[len(prefix):].isdigit()]
    tid = f"{prefix}{max(numbers, default=0) + 1}"
    lines = lines_of(text_read)
    at = section_end(config, path, lines, section)
    lines[at:at] = [f"- [ ] {tid} {text}\n"] + [f"  {line}\n" for line in extra]
    change = FileChange(path, history_path, text_read, history_read, "".join(lines), None, edited=[tid],
                        messages=[f"added {tid} in {config.shown(path)}"])
    return apply(config, [change], f"add {tid}")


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

HUNK_RE = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", re.M)


def changed_lines(top, rel):
    """"line 6", "lines 3, 7-8": the lines of `rel` (from the top level `top`) that differ from HEAD; a hunk that
    only removes lines names the line it follows. "changed" when git cannot tell."""
    diff = tasklib.git(top, "diff", "--no-color", "--no-ext-diff", "-U0", "HEAD", "--", rel, text=True)
    spans = []
    for m in HUNK_RE.finditer(diff.stdout if diff.returncode == 0 else ""):
        start, count = int(m.group(1)), int(m.group(2) or 1)
        spans.append(str(max(start, 1)) if count <= 1 else f"{start}-{start + count - 1}")
    if not spans:
        return "changed"
    return f"line{'s' * (len(spans) > 1 or '-' in spans[0])} {', '.join(spans)}"


def refuse_uncommitted(config):
    """Refuse when the tracker folder holds uncommitted edits (staged, unstaged or new files), naming each file and
    its changed lines: they are the person's own edits, never committed under an agent's change (W-110). Returns the
    folder's top level."""
    top = tasklib.git(config.root, "rev-parse", "--show-toplevel", text=True)
    if top.returncode != 0:
        raise Refusal(f"{config.root} is not inside a git repository")
    top = top.stdout.strip()
    status = tasklib.git(top, "status", "--porcelain=v1", "-z", "--untracked-files=all", text=True)
    if status.returncode != 0:
        raise Refusal(f"git status failed in {top}: {one_line(status.stderr)}")
    items, named = status.stdout.split("\0"), []
    i = 0
    while i < len(items):
        item = items[i]
        i += 1
        if not item:
            continue
        code, rel = item[:2], item[3:]
        if "R" in code or "C" in code:
            i += 1                      # the rename's source path follows
        if code == "??":
            what = "new file"
        elif "D" in code:
            what = "deleted"
        else:
            what = changed_lines(top, rel)
        named.append(f"{rel} ({what})")
    if named:
        raise Refusal(f"the tracker folder {top} holds uncommitted edits: {'; '.join(named)}; commit or drop them "
                      f"first, task.py commits only its own change")
    return top


def commit_changes(config, changes, subject, messages):
    """Write the changes and commit their files in the tracker folder as one commit (W-110). A failed commit puts the
    files back as they were read and refuses: nothing changed."""
    write_changes(config, changes)
    paths = [p for c in changes for p in ((c.history_path,) if c.history is not None else ()) + (c.path,)]
    added = tasklib.git(config.root, "add", "--", *paths, text=True)
    done = added if added.returncode != 0 else tasklib.git(
        config.root, "commit", "-q", "-F", "-", "--", *paths, text=True,
        input=subject + "\n\n" + "".join(m + "\n" for m in messages))
    if done.returncode != 0:
        for c in changes:
            for path, read in ((c.path, c.read), (c.history_path, c.history_read)):
                if read is None:
                    if os.path.exists(path):
                        os.remove(path)
                else:
                    write_atomic(path, read)
        tasklib.git(config.root, "reset", "-q", "--", *paths)
        raise Refusal(f"git could not commit the change, nothing changed: {one_line(done.stderr)}")


LINE_NO_RE = re.compile(r"\blines? \d+")


def check_rules(config, changes):
    """Refuse a change that breaks today's checker rules (tasklib.check_change: the full check's errors, forward-only
    status, claim and close rules), judged on the new texts with its docs read in the checkout. A problem the file
    already had before the change does not refuse it: the change did not bring it in."""
    new = {}
    for c in changes:
        new[c.path] = c.text
        if c.history is not None:
            new[c.history_path] = c.history

    def read(path):
        return new[path] if path in new else read_file(path)

    def key(p):                     # a problem without its line numbers, which the change may shift
        return p.path, LINE_NO_RE.sub("line", p.message)

    problems = []
    for c in changes:
        before = collections.Counter(key(p) for p in tasklib.check_change(c.path, c.read, c.read, read_file,
                                                                           config=config))
        for p in tasklib.check_change(c.path, c.read, c.text, read, config=config):
            if before[key(p)]:
                before[key(p)] -= 1     # the same problem was there before the change
            else:
                problems.append(p)
    if problems:
        raise Refusal("; ".join(f"{config.shown(p.path)}:{p.line}: {p.message}" for p in problems))


def apply(config, changes, subject, options=""):
    """Check the changes against the rules, then commit them (tracker folder) or write and stage their entries (a
    checkout's task files); every check runs before the first write. Returns the messages. `options`: the command
    line's `--root`/`--project`, repeated in the `stage` command a failed index write names."""
    check_rules(config, changes)
    messages = [m for c in changes for m in c.messages]
    if config.in_tracker:
        commit_changes(config, changes, subject, messages)
        return messages
    index = Index(config)
    writes = []
    for c in changes:
        history = c.history if c.history is not None else c.history_read
        w, m = plan_stage(config, index, c.path, c.touched, c.text, history)
        writes += w
        messages += m
    index.prepare(writes)
    write_changes(config, changes)
    try:
        index.write_all(writes)
    except NotStaged as e:
        ids = " ".join(tid for c in changes for tid in c.touched)
        raise NotStaged(f"{e}; the files are written but not staged: run `task.py {options}stage {ids}`") from None
    return messages


def close(config, closes, project, options=""):
    """Close (see the module doc) and commit or stage. Returns messages."""
    changes = plan_close(config, TaskFiles(config), closes, project)
    return apply(config, changes, "close " + " ".join(tid for tid, _ in closes), options)


# --- entry edits -------------------------------------------------------------------------------------------------

def tick_spans(text):
    return [m.span() for m in re.finditer(r"`[^`]*`", text)]


def outside_ticks(text, matches):
    """The first of `matches` that does not start inside a backtick span, or None."""
    ticks = tick_spans(text)
    return next((m for m in matches if not any(a <= m.start() < b for a, b in ticks)), None)


TITLE_END_RE = re.compile(r" (?=\[|\(`| — )")


def marker_re(head):
    return re.compile(rf"\[\s*{head}\s*:[^\[\]]*\]", re.IGNORECASE)


def set_marker(text, head, marker, after=None):
    """`text` (an entry's title line, no newline) with its `[<head>: …]` marker replaced by `marker`; without one
    `marker` goes right after the `[<after>: …]` marker, else right after the title (before the first other marker,
    backticked link or " — ")."""
    found = outside_ticks(text, marker_re(head).finditer(text))
    if found:
        return text[:found.start()] + marker + text[found.end():]
    anchor = outside_ticks(text, marker_re(after).finditer(text)) if after else None
    if anchor:
        at = anchor.end()
    else:
        start = len(tasklib.ENTRY_RE.match(text).group(0)) - len(tasklib.ENTRY_RE.match(text).group("rest"))
        title_end = outside_ticks(text, (m for m in TITLE_END_RE.finditer(text, start)))
        at = title_end.start() if title_end else len(text)
    return f"{text[:at]} {marker}{text[at:]}"


def edit_entry(config, files, tid, project, edit, message):
    """The FileChange of `edit(lines, entry, tasks_file)`, which changes the lines of the task file that holds `tid`
    in place."""
    tf = files.lookup(tid, project)
    found = [e for e in tf.entries if e.id == tid]
    if len(found) != 1:
        raise Refusal(f"{tid}: several entries in {config.shown(tf.path)}; give each its own ID first")
    text = files.texts[tf.path]
    lines = lines_of(text)
    edit(lines, found[0], tf)
    history_path = tasklib.done_history_path(tf.path)
    return FileChange(tf.path, history_path, text, read_file(history_path), "".join(lines), None, edited=[tid],
                      messages=[f"{message} in {config.shown(tf.path)}"])


def set_status(config, tid, word, evidence, project):
    marker = f"[status: {' '.join([word, *evidence])}]"

    def edit(lines, entry, tf):
        if tasklib.is_done(entry):
            raise Refusal(f"{tid} is done ({config.shown(tf.path)}:{entry.line})")
        no = entry.status.line if entry.status else entry.line
        lines[no - 1] = set_marker(lines[no - 1].rstrip("\n"), "status", marker) + "\n"

    change = edit_entry(config, TaskFiles(config), tid, project, edit, f"set {tid} to {marker}")
    return apply(config, [change], f"status {tid} {word}")


def set_spec(config, tid, word, evidence, doc, project):
    """Set the `[spec: <word> <evidence>]` marker of a spec's entry (W-112). For grilled, specced and ticketed the
    spec `doc` (a path from the root of the checkout task.py is run from) and its grilling records must hold there
    (grilling.check_spec); the marker's own shape is checked with the other rules."""
    marker = f"[spec: {' '.join([word, *evidence])}]"

    def edit(lines, entry, tf):
        if tasklib.is_done(entry):
            raise Refusal(f"{tid} is done ({config.shown(tf.path)}:{entry.line})")
        if word.lower() in tasklib.GRILLED_WORDS:
            check_spec_doc(config, tf, entry, word, doc)
        no = entry.spec.line if entry.spec else entry.line
        lines[no - 1] = set_marker(lines[no - 1].rstrip("\n"), "spec", marker, after="status") + "\n"

    change = edit_entry(config, TaskFiles(config), tid, project, edit, f"set {tid} to {marker}")
    return apply(config, [change], f"spec {tid} {word}")


def check_spec_doc(config, tf, entry, word, doc):
    """Refuse `word` for the spec entry `entry` of `tf` unless `doc` is a path the entry shows (compared as paths,
    no file read) and that spec and its grilling records hold in the checkout task.py is run from."""
    import grilling
    tid, checkout = entry.id, config.docs_top
    if not doc:
        raise Refusal(f"{tid}: '{word}' needs the spec document: pass --doc <path from the root of {checkout}>, so "
                      f"its grilling records are checked")
    path = os.path.normpath(os.path.join(checkout, doc))
    shown = [rel for _, text in entry.lines for rel in tasklib.TICK_RE.findall(text)]
    near = config.docs_folder(os.path.dirname(tf.path))
    if not any(path in (os.path.normpath(os.path.join(base, rel)) for base in (checkout, near)) for rel in shown):
        listed = ", ".join(f"`{rel}`" for rel in shown) or "none"
        raise Refusal(f"{tid}: spec document {doc} is not a path the entry shows (it shows: {listed}); name the "
                      f"spec in the entry first")
    if not os.path.isfile(path):
        raise Refusal(f"{tid}: spec document {doc} not found in {checkout}")
    problems = grilling.check_spec(path, read_file, config, as_spec=True)
    if problems:
        raise Refusal(f"{tid}: '{word}' refused, the grilling records of {doc} do not hold: "
                      + "; ".join(f"{os.path.relpath(p.path, checkout)}:{p.line}: {p.message}" for p in problems))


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


@contextlib.contextmanager
def locked(config):
    """Hold the lock of the checkout that holds `config.root` (its tracker folder, when moved there) while a command
    reads, writes and commits: a second task.py waits up to LOCK_WAIT seconds, then refuses (W-110)."""
    top = tasklib.find_up(config.root, ".git", os.path.exists)
    folders = tasklib.git_folders(top) if top else None
    if folders is None:
        yield
        return
    with open(os.path.join(folders[0], LOCK_FILE), "a+b") as f:
        deadline = time.monotonic() + LOCK_WAIT
        while not _try_lock(f):
            if time.monotonic() > deadline:
                raise Refusal(f"another task.py has held {os.path.join(folders[0], LOCK_FILE)} for {LOCK_WAIT} s; "
                              f"run again when it is done")
            time.sleep(0.05)
        try:
            yield
        finally:
            _unlock(f)


try:
    import fcntl

    def _try_lock(f):
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False

    def _unlock(f):
        fcntl.flock(f, fcntl.LOCK_UN)
except ImportError:          # Windows
    import msvcrt

    def _try_lock(f):
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False

    def _unlock(f):
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def open_tracker(config):
    """(config, messages): `config` moved into the repository's tracker folder (tasklib.tracker_config). When the
    repository has a branch `tracker` (local, else on a remote: a fresh clone) but no checkout of it, the folder
    `<main checkout>-tracker` is created first (W-110). Without such a branch the config stays as it is: the task
    files of the checkout are used (until the repository is migrated)."""
    moved = tasklib.tracker_config(config)
    if moved.in_tracker:
        return moved, []
    top = tasklib.find_up(os.path.realpath(config.root), ".git", os.path.exists)
    folders = tasklib.git_folders(top) if top else None
    if folders is None:
        return config, []
    refs = tasklib.git(top, "for-each-ref", "--format=%(refname)", f"refs/heads/{tasklib.TRACKER_BRANCH}",
                       f"refs/remotes/*/{tasklib.TRACKER_BRANCH}", text=True).stdout.split()
    if not refs:
        return config, []
    local = f"refs/heads/{tasklib.TRACKER_BRANCH}"
    folder = (tasklib.main_checkout(top) or top) + "-tracker"
    if os.path.lexists(folder):
        raise Refusal(f"the tracker folder {folder} already exists but is no checkout of branch "
                      f"{tasklib.TRACKER_BRANCH}; move it away or check out {tasklib.TRACKER_BRANCH} there")
    if local in refs:
        args = [folder, tasklib.TRACKER_BRANCH]
    else:
        remote = next((r for r in refs if r == f"refs/remotes/origin/{tasklib.TRACKER_BRANCH}"), refs[0])
        args = ["--track", "-b", tasklib.TRACKER_BRANCH, folder, remote[len("refs/remotes/"):]]
    added = tasklib.git(top, "worktree", "add", "-q", *args, text=True)
    if added.returncode != 0 and tasklib.tracker_config(config).in_tracker:
        return tasklib.tracker_config(config), []       # another task.py created it at the same moment
    if added.returncode != 0:
        raise Refusal(f"could not create the tracker folder {folder}: {one_line(added.stderr)}")
    moved = tasklib.tracker_config(config)
    if not moved.in_tracker:
        raise Refusal(f"created the tracker folder {folder}, but it holds no folder for {config.root}")
    return moved, [f"created the tracker folder {folder}"]


# --- sync with the remote (W-111) --------------------------------------------------------------------------------

SYNC_WAIT = 20      # seconds all fetches and pushes of one command may take together, so a second task.py waiting
                    # for the lock (LOCK_WAIT) does not give up while this one syncs


class Offline(Exception):
    """The remote did not answer (or not in time); the message is git's reason."""


class Unsynced(Exception):
    """The local commits of the tracker branch conflict with the remote's; the message says how to resolve it."""


class Sync:
    """The tracker folder `top` and the remote its branch is pushed to: `name` (a remote), `ref` (the branch there),
    `upstream` (False: not yet the branch's upstream, so the first push sets it). Its network calls share SYNC_WAIT."""

    def __init__(self, top, name, ref, upstream):
        self.top, self.name, self.ref, self.upstream = top, name, ref, upstream
        self.deadline = time.monotonic() + SYNC_WAIT

    @classmethod
    def of(cls, top):
        """The tracker branch's upstream, else `origin` when the repository has one; None: no remote, no sync."""
        branch = f"branch.{tasklib.TRACKER_BRANCH}"
        name = tasklib.git(top, "config", "--get", f"{branch}.remote", text=True).stdout.strip()
        ref = tasklib.git(top, "config", "--get", f"{branch}.merge", text=True).stdout.strip()
        if name and name != "." and ref:
            return cls(top, name, ref, True)
        if "origin" in tasklib.git(top, "remote", text=True).stdout.split():
            return cls(top, "origin", f"refs/heads/{tasklib.TRACKER_BRANCH}", False)
        return None

    def network(self, *args):
        """A fetch, push or ls-remote within what is left of SYNC_WAIT; raises Offline when it gets no answer."""
        left = min(tasklib.NETWORK_WAIT, self.deadline - time.monotonic())
        if left <= 0:
            raise Offline(f"no answer within {SYNC_WAIT} s")
        done = tasklib.git(self.top, *args, text=True, network=True, timeout=left)
        if done.returncode == tasklib.TIMED_OUT:
            raise Offline(done.stderr)
        return done

    def pull(self):
        """Fetch the remote's branch and rebase the local commits onto it. True: the remote had commits this branch
        lacked. Raises Offline, or Unsynced after aborting a conflicting rebase (the folder stays as it was)."""
        fetched = self.network("fetch", "-q", self.name, self.ref)
        if fetched.returncode != 0:
            listed = self.network("ls-remote", "--exit-code", self.name, self.ref)
            if listed.returncode == 2:
                return False            # the remote answers but has no such branch yet: the push creates it
            raise Offline(fetched.stderr)
        if tasklib.git(self.top, "merge-base", "--is-ancestor", "FETCH_HEAD", "HEAD").returncode == 0:
            return False
        if tasklib.git(self.top, "rebase", "-q", "FETCH_HEAD").returncode != 0:
            tasklib.git(self.top, "rebase", "--abort")
            branch = self.ref.removeprefix("refs/heads/")
            raise Unsynced(f"the tracker branch in {self.top} and {branch} on {self.name} change the same lines. To "
                           f"resolve: `git -C {self.top} pull --rebase {self.name} {branch}`, fix the conflict, "
                           f"`git -C {self.top} rebase --continue`, `git -C {self.top} push {self.name} "
                           f"{tasklib.TRACKER_BRANCH}:{self.ref}`")
        return True

    def kept(self, why):
        return (f"note: the change is committed in {self.top} but not pushed ({one_line(why)}); it goes with the "
                f"next change")

    def before(self):
        """Before a change: bring the remote's commits in, so the change is made on the newest state. Returns the
        note for an unreachable remote (then nothing is pushed), else None; refuses on a conflict."""
        try:
            self.pull()
        except Offline as e:
            return self.kept(f"{self.name} is not reachable: {e}")
        except Unsynced as e:
            raise Refusal(f"{e}; then run task.py again") from None
        return None

    def push(self):
        """After a change: push the branch. When the push fails and the remote moved on, pull and push once more.
        Returns the notes (empty when pushed)."""
        args = ("push", "-q", *(() if self.upstream else ("-u",)), self.name, f"{tasklib.TRACKER_BRANCH}:{self.ref}")
        try:
            pushed = self.network(*args)
            if pushed.returncode != 0 and self.pull():
                pushed = self.network(*args)
        except Offline as e:
            return [self.kept(f"{self.name} is not reachable: {e}")]
        except Unsynced as e:
            return [f"note: the change is committed but not pushed: {e}"]
        return [] if pushed.returncode == 0 else [self.kept(f"{self.name} refused the push: {pushed.stderr}")]


def default_root():
    return (tasklib.find_root(os.getcwd())
            or tasklib.find_root(os.path.dirname(os.path.abspath(__file__))))


def run(config, args):
    """Run the command of `args` on `config` under the lock; returns its messages. In the tracker folder the branch
    is synced with its remote before and after the change (W-111)."""
    if not config.in_tracker:
        return command(config, args)
    sync = Sync.of(refuse_uncommitted(config))
    if sync is None:
        return command(config, args)
    offline = sync.before()
    messages = command(config, args)
    return messages + ([offline] if offline else sync.push())


def command(config, args):
    """Run the command of `args` on `config`; returns its messages."""
    if args.command == "stage":
        return stage(config, args.ids, args.project)
    if args.command == "move":
        return move(config, args.id, args.section, args.project)
    if args.command == "add":
        return add(config, args.prefix, args.text, args.section, args.line, args.project)
    if args.command == "block":
        return block(config, args.id, args.blockers, args.project)
    if args.command == "unblock":
        return unblock(config, args.id, args.blockers, args.project)
    if args.command == "line":
        return add_line(config, args.id, args.text, args.project)
    if args.command == "claim":
        return claim(config, args.id, args.route, args.project)
    if args.command == "status":
        return set_status(config, args.id, args.word, args.evidence, args.project)
    if args.command == "spec":
        return set_spec(config, args.id, args.word, args.evidence, args.doc, args.project)
    closes = [(args.id, args.outcome)] + [tuple(a) for a in args.also]
    closes = [(tid, one_line_text(outcome, f"{tid}: the outcome")) for tid, outcome in closes]
    options = "".join(f"--{name} {shlex.quote(value)} " for name, value in
                      (("root", args.root), ("project", args.project)) if value)
    return close(config, closes, args.project, options)


def run_command(config, args):
    """Open the tracker folder (creating it when missing) and run a ticket command there under the lock."""
    config, created = open_tracker(config)
    if config.in_tracker and args.command == "stage":
        raise Refusal("nothing to stage: in the tracker folder task.py commits each change at once")
    with locked(config):
        return created + run(config, args)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="task.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--root")
    parser.add_argument("--project")
    sub = parser.add_subparsers(dest="command", required=True)
    p_close = sub.add_parser("close", help="turn entries into done lines at the top of Done (overflow to TASKS_Done.md)", description="turn entries into done lines at the top of Done (overflow to TASKS_Done.md)")
    p_close.add_argument("id")
    p_close.add_argument("outcome")
    p_close.add_argument("--also", nargs=2, action="append", default=[], metavar=("ID", "OUTCOME"))
    p_stage = sub.add_parser("stage", help="stage only the named entries (no tracker folder only)", description="stage only the named entries (no tracker folder only)")
    p_stage.add_argument("ids", nargs="+")
    p_status = sub.add_parser("status", help="set [status: <word> <evidence>]", description="set [status: <word> <evidence>]")
    p_status.add_argument("id")
    p_status.add_argument("word")
    p_status.add_argument("evidence", nargs="*")
    p_spec = sub.add_parser("spec", help="set a spec entry's [spec: <word> <evidence>]; grilled/specced/ticketed need --doc", description="set a spec entry's [spec: <word> <evidence>]; grilled/specced/ticketed need --doc")
    p_spec.add_argument("id")
    p_spec.add_argument("word")
    p_spec.add_argument("evidence", nargs="*")
    p_spec.add_argument("--doc")
    p_claim = sub.add_parser("claim", help="move an open entry to In progress with — started <today>; spec tickets need --route", description="move an open entry to In progress with — started <today>; spec tickets need --route")
    p_claim.add_argument("id")
    p_claim.add_argument("--route")
    p_line = sub.add_parser("line", help="append an indented line; a Next: line replaces the old one", description="append an indented line; a Next: line replaces the old one")
    p_line.add_argument("id")
    p_line.add_argument("text")
    for name in ("block", "unblock"):
        what = "add to" if name == "block" else "take out of"
        p_block = sub.add_parser(name, help=f"{what} the entry's Blocked by: list", description=f"{what} the entry's Blocked by: list")
        p_block.add_argument("id")
        p_block.add_argument("blockers", nargs="+")
    p_move = sub.add_parser("move", help="move an open entry to another section (Done only through close)", description="move an open entry to another section (Done only through close)")
    p_move.add_argument("id")
    p_move.add_argument("section")
    p_add = sub.add_parser("add", help="add a new entry with the next ID at the end of a section (default Open)", description="add a new entry with the next ID at the end of a section (default Open)")
    p_add.add_argument("prefix")
    p_add.add_argument("text")
    p_add.add_argument("--section", default="Open")
    p_add.add_argument("--line", action="append", default=[])
    sub.add_parser("migrate", help="move the repository's ticket state onto the branch tracker (once)",
                   description="move the task files, Done histories, tooling and spec status lines onto the orphan "
                               "branch tracker in <checkout>-tracker and remove them from the working branch")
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
        if args.command == "migrate":
            import migrate
            try:
                with locked(config):
                    messages = migrate.migrate(config, Sync.of)
            except migrate.Refusal as e:
                raise Refusal(str(e)) from None
        else:
            messages = run_command(config, args)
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
