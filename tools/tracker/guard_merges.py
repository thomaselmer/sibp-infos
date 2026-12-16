"""The guard's merge check (a module of guard.py): `git merge` in a shell command (Claude Code and Codex).

A command running `git merge` (also behind env/time/command/xargs, in groups, `bash -c`, by full path) is refused while
any ticket in any TASKS.md is `merged` on the branch it merges into or on a branch it merges in, and not yet `reviewed`.
The branch is that of the merge's working directory (cwd of the hook, moved by `cd <dir>` and `git -C <dir>`;
changed by `git switch|checkout <branch>` earlier in the command). A directory or branch the guard cannot work out is
refused.
Coverage, per ticket: every non-merge commit a source brings in (`<target>..<source>`) whose subject names a ticket
with a `reviewed`/`accepted` marker naming a commit must be that commit or an ancestor of it; the rules, what passes
and which git calls it costs: coverage_reasons. No override.
Not judged: the merge inside a `git pull`, and a person's own merges in a terminal (no hook runs there). Fast-forward
merges are judged like others.
Known gap: the guard runs before the command, so `git fetch … && git merge origin/x` is judged on `origin/x` as it was
before the fetch. Git starts only for a `git merge`: `git symbolic-ref` for its branch, then the calls of the coverage.
"""
import os
import re
from collections import namedtuple

from guard_repos import (config_of, judging_root, load_tasklib, local_path_rows, project_judging_root, Reason,
                         tasks_config, ticket_lookup, TicketFinder, wording)
from guard_shell import git_calls, unresolvable

MERGE_OPTS_WITH_VALUE = {"-m", "--message", "-F", "--file", "-s", "--strategy", "-X", "--strategy-option",
                         "--into-name"}
# options after which `git merge` ends, resumes or only prints help: no new code comes in
MERGE_NON_MERGING = {"--abort", "--quit", "--continue", "--help", "-h"}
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
AMBIGUOUS_SUBJECT = ("`{shown}` names {tid}, which is ambiguous: {where}. Rule: a commit that names a ticket is "
                     "judged against that ticket's marker. Way forward: merge from the project's directory, or report "
                     "this to {who}.")
UNRESOLVED_TARGET = ("`git merge` into a commit the guard cannot work out (after `git switch --detach`, `--orphan`, "
                     "a start point `-` or a variable, on a branch without commits, …) while a reviewed or accepted "
                     "ticket's commit is known to the repository. Rule: a merge is judged against the commit it "
                     "merges into. Way forward: switch to or create the branch in a command of its own, then merge.")
# A `git switch|checkout` earlier in the command: the branch it moves to (a name, DETACHED or UNKNOWN) and, for a branch
# it creates, the revision that branch starts from (UNKNOWN when it cannot be known); None for an existing branch.
Switch = namedtuple("Switch", "branch start")
MergeCall = namedtuple("MergeCall", "directory switched sources")  # directory None: cannot be resolved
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
    return load_tasklib().git(directory, "show-ref", "--verify", "-q", "refs/heads/" + name).returncode == 0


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


def git_merge_calls(command, cwd):
    """Every `git merge` in a shell command (guard_shell.git_calls), in order, as MergeCall(directory, Switch earlier
    in the command or None, merge sources)."""
    calls, switched = [], {}
    for here, sub, args in git_calls(command, cwd):
        if sub == "merge":
            options, sources = merge_args(args)
            if not MERGE_NON_MERGING & set(options):
                calls.append(MergeCall(here, switched.get(here), tuple(sources)))
        elif sub in ("switch", "checkout") and here:
            target = switch_target(sub, args, here, switched.get(here))
            if target:
                switched[here] = target
    return calls


def current_branch(directory):
    """The checked-out branch of the repository at `directory`, or None (no repository, detached HEAD)."""
    r = load_tasklib().git(directory, "symbolic-ref", "--short", "-q", "HEAD", text=True)
    return r.stdout.strip() or None if r.returncode == 0 else None


def resolve_commits(directory, revisions):
    """{revision: full commit hash} of the revisions that name a commit in the repository at `directory`, from one
    `git cat-file --batch-check`; {} outside a repository."""
    revisions = list(dict.fromkeys(r for r in revisions if r and "\n" not in r and "\0" not in r))
    if not revisions:
        return {}
    r = load_tasklib().git(directory, "cat-file", "--batch-check=%(objectname) %(objecttype)", text=True,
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
        shapes.append(f"{e.id}: {load_tasklib().rules(u.tasks_file.config).shapes[e.status.word]}")
    count = sum(len(u.lines) for u in uncovered)
    return (f"merging {source} into {into} brings in {count} commit(s) of reviewed or accepted tickets that their "
            f"review did not cover: {' | '.join(parts)}. Rule: every commit that names a ticket with a reviewed or "
            "accepted marker is the marker's commit or an ancestor of it. "
            + COVERAGE_WAY_FORWARD.format(who=mj.who, shape="; ".join(shapes)))


def git_failed_refusal(mj, directory, call, result, source):
    return (f"`git {call}` failed in {directory} ({result.stderr.strip() or f'exit {result.returncode}'}), so the "
            f"guard cannot tell which commits merging {source} brings in. Rule: a merge whose review coverage cannot "
            f"be checked is refused. {GIT_FAILED_WAY_FORWARD.format(who=mj.who)}")


def merge_sources(directory, call, into):
    """(sources, {source: full hash} already known) of a merge: its sources, or else the upstream of `into` (none, or
    a detached HEAD: no sources)."""
    if call.sources:
        return list(dict.fromkeys(call.sources)), {}
    upstream = f"{into}@{{upstream}}" if into else None
    r = load_tasklib().git(directory, "rev-parse", "--verify", "-q", upstream, text=True) if upstream else None
    if r is None or r.returncode != 0:
        return [], {}
    return [upstream], {upstream: r.stdout.strip()}


def covering_roots(event, judge):
    """The roots whose task files the commit subjects of a merge judged with `judge` can be looked up in (as
    ticket_lookup does): `judge`, and when it is the guard's own root, the root that judges each project of its
    `local_paths` table. Reads the file system only: no git."""
    roots = [judge]
    if judge == event.root:
        config = config_of(judge)
        roots += [project_judging_root(config, event.root, name)
                  for name in dict.fromkeys(name for name, _ in local_path_rows(config))]
    return list(dict.fromkeys(roots))


def coverage_reasons(event, judge, merge_judge, call, branch):
    """[Reason] of the `git merge` `call` on `branch` (DETACHED on a detached HEAD), judged with `judge`
    (`merge_judge(root)`: the MergeJudge of a root): every non-merge commit a source brings in (`<target>..<source>`)
    whose subject names a ticket (SUBJECT_TICKET_RE, resolved like a `Ticket:` line in the merge's directory) with a
    `reviewed`/`accepted` marker naming a commit must be that commit or an ancestor of it. Commits naming no ticket, a
    ticket without such a marker or with a marker commit unknown to the repository, and a ticket found twice none of
    whose entries has such a marker pass. No sources: the upstream of the branch (none: nothing to check). A target
    that names no commit, a ticket found twice with such a marker, or a failing git call refuses the merge. Starts git
    only when some marker of a root the subjects can be looked up in (covering_roots) names a commit: then
    `git rev-parse` for the upstream of a merge without a source, one `git cat-file --batch-check` for the target, the
    sources and every marker commit, one `git log` per source and one `git rev-list` per ticket with commits beyond
    its marker commit."""
    mj = merge_judge(judge)
    covering = [e for root in covering_roots(event, judge) for _, e in merge_judge(root).covering]
    if not covering:
        return []
    tasklib, directory = load_tasklib(), call.directory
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
                try:
                    found[key] = finder.find(ticket_lookup(event.root, judge, *key))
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
        r = load_tasklib().git(directory, "rev-list", *candidates, "^" + marker, exclude, text=True)
        if r.returncode != 0:
            return [], r
        beyond = set(r.stdout.split())
        lines = [line for sha, line in t.commits if sha in beyond]
        if lines:
            uncovered.append(Uncovered(t.tasks_file, t.entry, lines))
    return uncovered, None


def check_merge(event, command):
    """[Reason] of the shell command `command`, one judgement per `git merge` in it."""
    reasons = []
    merge_judges, parsed = {}, {}  # root -> MergeJudge, parsed once per hook call and only when needed

    def merge_judge(root):
        if root not in merge_judges:
            config = tasks_config(root)
            markers = load_tasklib().merge_markers(config, parsed)
            merge_judges[root] = MergeJudge(config, markers.merged, markers.covering, wording(root).who, parsed)
        return merge_judges[root]

    for call in dict.fromkeys(git_merge_calls(command, event.cwd)):
        if call.directory is None:
            reasons.append(Reason(event.root, "`git merge` in a directory the guard cannot work out (a `cd` or "
                                  "`git -C` to a variable, `cd -`, …). Rule: a merge is judged on the branch of its "
                                  f"directory. {UNRESOLVED_WAY_FORWARD}"))
            continue
        judge = judging_root(event.root, call.directory)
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
        shape = load_tasklib().rules(mj.config).shapes["reviewed"]
        for name, direction in targets:
            for path, entry in mj.by_branch.get(name, []):
                what = (f"so `git merge` on {name} is refused" if direction == "into"
                        else f"so merging {name} is refused")
                reasons.append(Reason(judge, f"{entry.id} ({mj.config.shown(path)}): merged into "
                                      f"{name} but not reviewed, {what}. Rule: every merge into a branch is reviewed "
                                      f"before the next one. "
                                      f"{MERGE_WAY_FORWARD.format(who=mj.who, shape=shape)}"))
    return list(dict.fromkeys(reasons))
