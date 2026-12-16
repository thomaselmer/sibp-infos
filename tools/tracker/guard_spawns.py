"""The guard's spawn check (a module of guard.py): Agent / Workflow / spawn_agent.

Every `Ticket: [<project>] <letters>-<n>` line found in any string of tool_input (any prefix; an ID the repository does
not use has no entry) must name an entry that is `ready` or later with a grilled-or-later spec (or a confirmed
diagnosis, W-104) and whose `Blocked by` tickets are finished (done, `reviewed` or `accepted`:
tasklib.blocker_finished), or that carries a decider's override.
Limit (W-91): Codex (app-server 0.175.0-0.177.0) sends a spawn as `collaborationspawn_agent` with `tool_input.message`
encrypted, so this check cannot read a `Ticket:` line there and protects Claude Code sessions only.
"""
import re

from guard_repos import config_of, judging_root, load_tasklib, Reason, ticket_lookup, TicketFinder, wording

# `Ticket: [<project>] <letters>-<n>`: any prefix, so an ID this repository does not use (a `W-` ID in a `T-`-only
# repository) is judged as "no entry" instead of being skipped.
TICKET_RE = re.compile(r"\bTicket:[ \t]*(?:(?P<project>[A-Za-z0-9][\w.-]*)[ \t]+)?(?P<id>[A-Za-z]+-\d+)\b")
NO_TICKET_LINE = ("If this spawn does not implement the ticket: a reviewer or research prompt carries no `Ticket:` "
                  "line; leave it out and spawn again.")


def way_forward(root):
    w = wording(root)
    return (f"Way forward: report this to {w.who}. The ticket needs [status: ready] or later, a spec grilled or "
            f"later (the [spec: …] marker of the spec entry its `Spec: <ID>` line names) and its blockers done, "
            f"reviewed or accepted, or {w.who} writes [override: {w.marker_name} <date> \"<their words>\"] into the "
            f"entry. Agents never write an override themselves.")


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


def judge_ticket(finder, lookup):
    """Deny reason for spawning an implementer for the ticket of `lookup`, or None when it may start. With a project
    (named in the line or of the working directory) only that project is searched; with none, every project is.
    Raises tasklib.AmbiguousEntry."""
    root, tid = lookup.root, lookup.tid
    tasklib = load_tasklib()
    found = finder.find(lookup)
    if found is None:
        return (f"{tid}: no entry in {searched(config_of(root), tid, finder.project(lookup))}. Rule: a spawned "
                f"implementer needs a ticket entry. {way_forward(root)}")
    tf, entry = found
    if entry.override:
        return None
    where = tf.config.shown(tf.path)
    rule = ("Rule: an implementer is spawned only for a ticket that is ready or later with a grilled spec, whose "
            "blockers are done, reviewed or accepted.")

    def refuse(msg):
        return f"{tid} ({where}): {msg}. {rule} {way_forward(root)}"

    if entry.status is None:
        return refuse("no status marker (plain task)") + f" {NO_TICKET_LINE}"
    if tasklib.status_rank(entry.status.word) < tasklib.status_rank("ready"):
        return refuse(f"status '{entry.status.word}', not ready")
    gate = tasklib.spec_gate(tf, entry)
    if gate:
        return refuse(gate.reason)
    blockers = tasklib.unfinished_blockers(tf, entry)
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
    judge = judging_root(event.root, event.cwd)
    tasklib = load_tasklib()
    finder = TicketFinder(event.cwd)
    reasons = []
    for named, tid in tickets:
        lookup = ticket_lookup(event.root, judge, named, tid)
        try:
            reason = judge_ticket(finder, lookup)
        except tasklib.AmbiguousEntry as e:
            reason = (f"{e}. Rule: the ticket must be found in exactly one TASKS.md. Way forward: write the "
                      f"project into the line (`Ticket: <project> {tid}`) or spawn from the project's "
                      "directory.")
        if reason:
            reasons.append(Reason(lookup.root, reason))
    return reasons
