#!/usr/bin/env python3
"""Check every task file of a repository against the tracker rules.

The task files, their ID prefixes and the deciders come from `tracker.toml` at the repository root: `--root`, or
else the nearest folder above this script that holds one.

Full mode (default): prints one line per problem, `<file>:<line>: <severity>: <message>`, and exits 0.
Silent when all is well. Usage: check_tasks.py [--root <repository>] [--pre-commit] [--group-specs]
       [--warnings [--session <project>|.]]

The session-start report runs `--group-specs --warnings`: `--group-specs` folds the "spec not grilled" warnings of
one spec into one line with the ticket count (the default output lists every ticket); `--warnings` reports every
problem as a warning, since nothing is refused at session start (the pre-commit check keeps its errors), and lists
lines over the limit only of unfinished entries. More than MAX_LONG_LINES of them in a task file of the session
become one instruction to shorten them with `task.py reword` (W-127). The session's task files: with
`--session <project>` that project's, with `--session .` the repository's own; in a repository with one task file
always that file; else none.

Pre-commit mode (--pre-commit): checks the staged task files against HEAD, prints only the problems that refuse
a commit and exits 1 when there are any. In a repository with a tracker folder, a commit made outside it that adds a
task file or a Done history is refused (W-113). The config is the tracker folder's `tracker.toml` when the repository
has one (tasklib.config_path), also for a working branch without its own.

Full mode reads the task files of the repository's tracker folder (its worktree on branch `tracker`, W-107) when it
has one, shown relative to the root (`../<checkout>-tracker/TASKS.md`); specs stay in the root's checkout. Pre-commit
mode checks the staged files of the root's checkout.

Specs and their grilling records are checked when `task.py spec` sets `grilled`, `specced` or `ticketed`
(`grilling.py`, W-107 R5.19), not here: a spec carries no `Status:` line that would mark it (W-117).

A missing or invalid `tracker.toml` is reported on stderr with exit code 2.
"""
import argparse
import os
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tasklib  # noqa: E402


def group_by_spec(problems):
    """The problems with those that share a `group` (same file, same spec reason) folded into the first one:
    `<reason>; awaiting review: <n> tickets (<ids>)`."""
    members = {}
    for p in problems:
        if p.group:
            members.setdefault((p.path, p.group), []).append(p)
    out = []
    for p in problems:
        if not p.group:
            out.append(p)
        elif members[(p.path, p.group)][0] is p:
            ps = members[(p.path, p.group)]
            ids = ", ".join(q.message.split(":", 1)[0] for q in ps)
            out.append(tasklib.Problem(p.path, p.line, p.severity,
                                       f"{p.group}; awaiting review: {len(ps)} ticket{'s' * (len(ps) != 1)} ({ids})"))
    return out


MAX_LONG_LINES = 5        # long lines of unfinished entries in a task file that session start only lists (W-127)


def session_files(config, session):
    """[(task file, project or None)] a session works on: of the project `session`, of the repository itself ("."),
    or the only task file of a repository with one; none when the session belongs to no project."""
    if len(config.task_files) == 1 and config.task_files[0].around_star is None:
        session = "."
    if not session:
        return []
    if session == ".":
        return [(path, None) for row in config.task_files if row.around_star is None for path in row.paths(config.root)]
    return [(row.path_of(config.root, session), session) for row in config.task_files if row.around_star is not None]


def shorten_long_lines(problems, config, root, session):
    """The session-start view of the long lines: those of done entries dropped; more than MAX_LONG_LINES in one task
    file of the session replaced by one instruction at the first of them. `config` is the tracker folder's, `root`
    what `task.py --root` gets."""
    problems = [p for p in problems if p.long_in is None or not tasklib.is_done(p.long_in)]
    for path, project in session_files(config, session):
        long_ones = [p for p in problems if p.long_in is not None and p.path == path]
        if len(long_ones) <= MAX_LONG_LINES:
            continue
        ids = ", ".join(dict.fromkeys(p.long_in.id or f"line {p.line}" for p in long_ones))
        command = shlex.join(["python3", os.path.join(HERE, "task.py"), "--root", root,
                              *(("--project", project) if project else ()), "reword"])
        told = tasklib.Problem(path, long_ones[0].line, "warning",
                               f"{len(long_ones)} lines over {tasklib.MAX_LINE} characters in unfinished entries: "
                               f"{ids}. Shorten them in this session, each with `{command} <id> '<beginning of the "
                               f"line>' '<new text>'` (single quotes: in double ones the shell runs text in "
                               f"backticks); keep every quote of {tasklib.rules(config).who} word for "
                               f"word and every decision; longer material may move into a linked document; leave a "
                               f"line that cannot get shorter")
        problems = [told if p is long_ones[0] else p for p in problems
                    if p is long_ones[0] or p.long_in is None or p.path != path]
    return problems


def report_refusal(problems, root, name):
    """Pre-commit output: one line per problem (path relative to `root`) and the refusal line; the exit code."""
    for p in problems:
        print(f"{os.path.relpath(p.path, root)}:{p.line}: {p.message}")
    if problems:
        print(f"commit refused by {name} ({tasklib.shown_path(__file__, root)} --pre-commit)", file=sys.stderr)
    return 1 if problems else 0


def pre_commit(root):
    """The pre-commit check of `root` (None: the nearest config above this script); the exit code. Raises
    ConfigError when no config applies or one is invalid."""
    config = tasklib.find_config(root, HERE)
    problems = tasklib.check_staged(config)
    return report_refusal(problems, config.root, f"{config.name} check-tasks")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root",
                    help=f"repository root holding {tasklib.CONFIG_FILE} (default: nearest above this script)")
    ap.add_argument("--pre-commit", action="store_true", help="check staged task files against HEAD; exit 1 on errors")
    ap.add_argument("--group-specs", action="store_true", help="one line per not-grilled spec instead of per ticket")
    ap.add_argument("--warnings", action="store_true", help="report every problem as a warning (session start)")
    ap.add_argument("--session", metavar="PROJECT", default="",
                    help="with --warnings: the session's project, or . for the repository's own task file")
    args = ap.parse_args(argv)
    try:
        if args.pre_commit:
            return pre_commit(args.root)
        config = tasklib.find_config(args.root, HERE)
    except tasklib.ConfigError as e:
        print(f"check-tasks: {e}", file=sys.stderr)
        return 2
    root = config.root
    tracker = tasklib.tracker_config(config)
    problems = tasklib.check_workspace(tracker)
    if args.warnings:
        problems = shorten_long_lines(problems, tracker, root, args.session)
    if args.group_specs:
        problems = group_by_spec(problems)
    for p in problems:
        severity = "warning" if args.warnings else p.severity
        print(f"{os.path.relpath(p.path, root)}:{p.line}: {severity}: {p.message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
