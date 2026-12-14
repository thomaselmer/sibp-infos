#!/usr/bin/env python3
"""Compare a vendored copy of this folder with the workspace folder it came from. Changes nothing.

Usage: compare.py <workspace> <copy>      (workspace: the git repository holding the original folder, or a folder in it;
                                           copy: the vendored folder)
Output: one line per difference, nothing when there is none.
Exit codes: 0 it ran (with or without difference lines); 1 it could not run, with the one line
`compare: cannot run: <reason>` (the copy, its SOURCE.md, the recorded commit, the rules file or the rules section
cannot be read or found); 2 wrong usage.

Lines (a path is relative to the copy's folder, or to the workspace root for the rules file):
    copy differs: <path> (changed|missing|extra)    the copy differs from the workspace folder at the recorded commit
    workspace changed since <commit>: <path>        a file of the workspace folder changed between the commit and HEAD
    rules changed since <commit>: <file> (<section>)  the rules section changed between the commit (the rules commit
                                                      when SOURCE.md names one) and HEAD

`<copy>/SOURCE.md` (and `SOURCE.md` at the top of the workspace folder; neither is compared) records where the copy
came from. The first four fields are required:

    | Field | Value |
    |---|---|
    | Origin | `<folder in the workspace repository>` |
    | Commit | `<commit hash of the workspace the copy was taken from>` |
    | Rules | `<file in the workspace repository holding the tracker rules>` |
    | Rules section | `<heading text of the section, without the #'s; backticks inside it are fine>` |
    | Rules commit | `<commit of the working branch the rules were taken at>` |   (optional; see below)

    ## Kept differences
    - `<path>` — <why the difference stays>

A kept path silences only the `copy differs` line of that file; its `workspace changed since` line is still
reported, so a newer workspace version is not missed; a kept rules file still reports the `rules changed` line.

Workspace changes are measured up to the `HEAD` of the workspace checkout, i.e. whatever branch it is on; the
session-start caller assumes the main checkout is on its main branch.

Tooling on the tracker branch (W-114): when the workspace has a tracker folder (its worktree on branch `tracker`,
tasklib.tracker_folder) holding the origin folder, `Commit` is a commit of the tracker branch and the folder's changes
are measured up to the tracker folder's `HEAD`. The rules file stays on the working branch: `Rules commit` names the
working-branch commit the rules section is compared from (without it: `Commit`), up to the checkout's `HEAD`.

Limits: files are compared byte for byte (a symlink by its link text, like git); end-of-line filters in the copy's
repository are not undone, both repositories commit LF.
"""
import hashlib
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import tasklib  # noqa: E402  (git, git_reader, COMMIT_RE, tracker_folder)

SOURCE = "SOURCE.md"
SKIP_DIRS = {"__pycache__", ".git"}
# The value runs to the last backtick of the row, so a heading such as ``Issue tracker = `TASKS.md` `` fits.
FIELD_RE = re.compile(r"^\|\s*(?P<key>[^|]+?)\s*\|\s*`(?P<value>.+)`\s*\|\s*$")
HEADING_RE = re.compile(r"^(?P<level>#{1,6}) +(?P<name>.+?)\s*$")
KEPT_RE = re.compile(r"^-\s+`(?P<path>[^`]+)`")
LINK_MODE = "120000"  # git's mode of a symlink; its blob holds the link text
REQUIRED_FIELDS = ("origin", "commit", "rules", "rules section")
RULES_COMMIT = "rules commit"  # optional


class Failure(Exception):
    """The comparison cannot run; the message is the reason shown after `compare: cannot run:`."""


@dataclass
class Source:
    """What `<copy>/SOURCE.md` records."""
    origin: str          # folder in the workspace repository, without slashes at the ends
    commit: str
    rules: str           # rules file in the workspace repository
    rules_section: str   # heading text of the rules section
    kept: set = field(default_factory=set)
    rules_commit: str = ""  # working-branch commit the rules are compared from; empty: `commit`

    @property
    def rules_base(self):
        return self.rules_commit or self.commit

    def relative(self, path):
        """`path` (relative to the workspace repository) relative to the origin folder."""
        return path[len(self.origin) + 1:]


def git(top, *args):
    """Output (text) of `git -C top <args>`; raises Failure when git is missing or exits non-zero."""
    try:
        result = tasklib.git(top, *args)
    except OSError as e:
        raise Failure(f"cannot run git ({e.strerror})")
    if result.returncode:
        raise Failure(f"git {args[0]} failed: {result.stderr.decode(errors='replace').strip() or result.returncode}")
    return result.stdout.decode(errors="replace")


def read_source(copy):
    """The `Source` recorded in `<copy>/SOURCE.md`; raises Failure when it cannot be read or a field is missing."""
    path = os.path.join(copy, SOURCE)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise Failure(f"cannot read {SOURCE} in the copy ({e.strerror})")
    except UnicodeDecodeError:
        raise Failure(f"cannot read {SOURCE} in the copy (not UTF-8 text)")
    fields, kept, in_kept = {}, set(), False
    for line in text.splitlines():
        if line.startswith("#"):
            in_kept = line.lstrip("# ").strip().lower() == "kept differences"
        elif in_kept and (m := KEPT_RE.match(line)):
            kept.add(m["path"])
        elif m := FIELD_RE.match(line):
            fields[m["key"].lower()] = m["value"]
    for key in REQUIRED_FIELDS:
        if key not in fields:
            raise Failure(f"{SOURCE} has no '{key.capitalize()}' field")
    for key in ("commit", RULES_COMMIT):
        if key in fields and not tasklib.COMMIT_RE.match(fields[key]):
            raise Failure(f"{SOURCE}: '{fields[key]}' is not a commit hash")
    return Source(fields["origin"].strip("/"), fields["commit"], fields["rules"], fields["rules section"], kept,
                  fields.get(RULES_COMMIT, ""))


def blob_sha(data):
    """The git blob hash of `data`."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree_files(top, source):
    """{path relative to the origin: blob sha} of the workspace folder at the recorded commit (SOURCE.md left out)."""
    out = git(top, "ls-tree", "-r", "-z", source.commit, "--", source.origin + "/")
    files = {}
    for entry in filter(None, out.split("\0")):
        meta, path = entry.split("\t", 1)
        rel = source.relative(path)
        if rel != SOURCE:
            files[rel] = meta.split()[2]
    return files


def file_sha(path):
    """The git blob hash of a file in the copy; of the link text for a symlink, like git."""
    if os.path.islink(path):
        return blob_sha(os.fsencode(os.readlink(path)))
    with open(path, "rb") as f:
        return blob_sha(f.read())


def copy_files(copy):
    """{path relative to the copy: full path} of the copy's files and symlinks (SOURCE.md and caches left out)."""
    files = {}
    for dirpath, dirs, names in os.walk(copy):
        linked_dirs = [d for d in dirs if os.path.islink(os.path.join(dirpath, d))]
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d not in linked_dirs]
        for name in names + linked_dirs:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, copy).replace(os.sep, "/")
            if rel != SOURCE and not name.endswith(".pyc"):
                files[rel] = full
    return files


def section(text, heading):
    """Text of the first section headed `<heading>` at any level (`#` to `######`), up to the next heading of the
    same or a higher level (its sub-headings belong to it), or None when there is none."""
    lines, level = [], None
    for line in text.splitlines():
        m = HEADING_RE.match(line)
        if level is None:
            if m and m["name"] == heading:
                level = len(m["level"])
        elif m and len(m["level"]) <= level:
            break
        else:
            lines.append(line)
    return "\n".join(lines).strip() if level is not None else None


def copy_lines(top, copy, source):
    """Difference lines between the copy and the workspace folder at the recorded commit."""
    in_workspace, in_copy = tree_files(top, source), copy_files(copy)
    if not in_workspace:
        raise Failure(f"no folder '{source.origin}' in the workspace at {source.commit[:8]}")
    lines = []
    for rel in sorted(in_workspace.keys() | in_copy.keys()):
        if rel in source.kept:
            continue
        if rel not in in_copy:
            lines.append(f"copy differs: {rel} (missing)")
        elif rel not in in_workspace:
            lines.append(f"copy differs: {rel} (extra)")
        elif file_sha(in_copy[rel]) != in_workspace[rel]:
            lines.append(f"copy differs: {rel} (changed)")
    return lines


def workspace_lines(top, source):
    """Lines for the workspace folder's files that changed between the recorded commit and HEAD."""
    out = git(top, "diff", "--name-only", "-z", source.commit, "HEAD", "--", source.origin + "/")
    rels = sorted(source.relative(path) for path in filter(None, out.split("\0")))
    return [f"workspace changed since {source.commit[:8]}: {rel}"
            for rel in rels if rel != SOURCE]


def rules_section_at(top, source, revision):
    """The rules section at `revision`; raises Failure when the file or the heading is not found."""
    text = tasklib.git_reader(top, revision)(os.path.join(top, source.rules))
    if text is None:
        hint = "" if source.rules_commit else (f"; with the tooling on the tracker branch, name the working-branch "
                                               f"commit in a 'Rules commit' field of {SOURCE}")
        raise Failure(f"rules file '{source.rules}' not found at {revision[:8]}{hint}")
    found = section(text, source.rules_section)
    if found is None:
        raise Failure(f"rules section '{source.rules_section}' not found in {source.rules} at {revision[:8]}")
    return found


def rules_lines(top, source):
    """The line for a changed rules section (none when it is the same)."""
    before = rules_section_at(top, source, source.rules_base)
    if before == rules_section_at(top, source, "HEAD"):
        return []
    return [f"rules changed since {source.rules_base[:8]}: {source.rules} ({source.rules_section})"]


def compare(workspace, copy):
    """All difference lines for the copy; raises Failure when the comparison cannot run."""
    source = read_source(copy)
    top = git(workspace, "rev-parse", "--show-toplevel").strip()
    for commit in dict.fromkeys((source.commit, source.rules_base)):
        git(top, "cat-file", "-e", commit + "^{commit}")
    tracker = tasklib.tracker_folder(top)
    tools_top = tracker if tracker and os.path.isdir(os.path.join(tracker, source.origin)) else top
    return copy_lines(top, copy, source) + workspace_lines(tools_top, source) + rules_lines(top, source)


def main(argv):
    """Command line entry; the exit code (see the module docstring)."""
    if len(argv) != 3:
        print("usage: compare.py <workspace> <copy>", file=sys.stderr)
        return 2
    try:
        for line in compare(argv[1], argv[2]):
            print(line)
    except Failure as e:
        print(f"compare: cannot run: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
