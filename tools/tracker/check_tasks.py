#!/usr/bin/env python3
"""Check every task file of a repository against the tracker rules.

The task files, their ID prefixes and the deciders come from `tracker.toml` at the repository root: `--root`, or
else the nearest folder above this script that holds one.

Full mode (default): prints one line per problem, `<file>:<line>: <severity>: <message>`, and exits 0.
Silent when all is well. Usage: check_tasks.py [--root <repository>] [--pre-commit] [--group-specs] [--warnings]

The session-start report runs `--group-specs --warnings`: `--group-specs` folds the "spec not grilled" warnings of
one spec into one line with the ticket count (the default output lists every ticket); `--warnings` reports every
problem as a warning, since nothing is refused at session start (the pre-commit check keeps its errors).

Pre-commit mode (--pre-commit): checks the staged task files against HEAD, prints only the problems that refuse
a commit and exits 1 when there are any.

Both modes also check specs and their grilling records (`grilling.py`, W-95): pre-commit every staged spec, full
mode only the specs that already have a `Grilling sources:` line.

A missing or invalid `tracker.toml` is reported on stderr with exit code 2.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grilling  # noqa: E402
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root",
                    help=f"repository root holding {tasklib.CONFIG_FILE} (default: nearest above this script)")
    ap.add_argument("--pre-commit", action="store_true", help="check staged task files against HEAD; exit 1 on errors")
    ap.add_argument("--group-specs", action="store_true", help="one line per not-grilled spec instead of per ticket")
    ap.add_argument("--warnings", action="store_true", help="report every problem as a warning (session start)")
    args = ap.parse_args(argv)
    try:
        config = tasklib.find_config(args.root, HERE)
    except tasklib.ConfigError as e:
        print(f"check-tasks: {e}", file=sys.stderr)
        return 2
    root = config.root
    if args.pre_commit:
        problems = tasklib.check_staged(config) + grilling.check_staged_specs(config)
        for p in problems:
            print(f"{os.path.relpath(p.path, root)}:{p.line}: {p.message}")
        if problems:
            print(f"commit refused by {config.name} check-tasks ({tasklib.shown_path(__file__, root)} --pre-commit)",
                  file=sys.stderr)
        return 1 if problems else 0
    problems = tasklib.check_workspace(config) + grilling.check_workspace_specs(config)
    if args.group_specs:
        problems = group_by_spec(problems)
    for p in problems:
        severity = "warning" if args.warnings else p.severity
        print(f"{os.path.relpath(p.path, root)}:{p.line}: {severity}: {p.message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
