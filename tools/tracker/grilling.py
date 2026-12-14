"""Grilling records and their answer traces, checked against the spec they feed (W-95, `docs/W-95_Grilling.md`).

A spec is a document whose first `Status:` line (`tasklib.spec_status`) is `grilled`, `specced` or `ticketed`.
Markup read here (the full template: ai-workspace `templates/grilling-record.md`):

- Spec header: one line `Grilling sources:` with backticked paths, comma-separated, relative to the spec's folder; a
  record that is a section of a file carries its heading's anchor (`T-223_Tickets.md#t-229`) and is read only within
  that section. Other sources go on an `Other sources:` line, which is not read.
- Spec body: `## Andreas's scenarios` with at least one list item and exactly one line `Owned by: <task ID>`.
- Record: points `- **R<round>.<question><letter>** (topic) text` (indented continuation lines belong to the point),
  unique within the record; a `## Answer trace` table `| Point | Andreas's words | Landed in | Spec sentence |`
  (a `|` inside a cell written `\\|`), one row per point; "Andreas's words" is the point's text; "Landed in" is
  `spec: <heading>` (the heading in a spec of the same project that lists the record, the spec sentence standing
  word for word under it), `ticket <ID>` or `deferred to <ID>` (a task of the project, Done included), or
  `dropped: "<Andreas's words>"`.

Interface:
    check_staged_specs(config) -> [Problem]      pre-commit: every spec the commit adds or changes, staged version
    check_workspace_specs(config) -> [Problem]   session start, full mode: working-tree specs that have a
                                                 `Grilling sources:` line
    check_spec(spec_path, read, config, run=None, as_spec=False) -> [Problem]   one spec and its records, all
                                                 errors; `as_spec`: check it though it has no `Status:` line (its
                                                 status lies in its tracker entry, W-112; `task.py spec`)
    Run(config, read, names)                     one check run: each file read once, each spec parsed once, each
                                                 project's task IDs loaded once; `names`: the `.md` paths (relative
                                                 to the root) with a `Grilling sources:` line in the version `read`
                                                 reads (sourced_names)

A config moved into the tracker folder (tasklib.tracker_config) works too: documents are read in its checkout
(`Config.docs_top`), task IDs in the tracker's task files (W-112).

`read` (path -> text or None): `tasklib.read_file` for the working tree, `tasklib.git_reader(root)` for the staged
version. The content of points and traces is not judged; Andreas does that at approval (R3.9).
"""
import os
import re
from dataclasses import dataclass

import tasklib

SOURCES = "Grilling sources:"
SOURCES_RE = re.compile(rf"^{re.escape(SOURCES)}(?P<rest>.*)$")
HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})\s+(?P<title>.+?)\s*#*\s*$")
POINT_RE = re.compile(r"^\s*- \*\*(?P<id>R\d+\.\d+[a-z]?)\*\*\s*(?:\([^)]*\)\s*)?(?P<text>.*)$")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\S")
CELL_SPLIT_RE = re.compile(r"(?<!\\)\|")
TRACE_TITLE = "Answer trace"
TRACE_COLUMNS = ("Point", "Andreas's words", "Landed in", "Spec sentence")
SCENARIOS_TITLES = ("Andreas's scenarios", "Andreas’s scenarios")
OWNED_RE = re.compile(r"^Owned by:\s*(?P<id>\S+)\s*$")
LANDED_SPEC_RE = re.compile(r"^spec:\s*(?P<heading>.+)$")
LANDED_ID_RE = re.compile(r"^(?P<kind>ticket|deferred to)\s+(?P<id>\S+)$")
LANDED_DROPPED_RE = re.compile(r"^dropped:\s*[\"“](?P<quote>.*\S.*)[\"”]$")


def problem(path, line, message):
    return tasklib.Problem(path, line, "error", message)


def norm(text):
    """Text with every run of whitespace made one space, trimmed: line breaks of a wrapped sentence do not count."""
    return " ".join(text.split())


def slug(title):
    """The anchor of a heading as Markdown renderers make it: lower case, punctuation dropped, spaces to dashes."""
    return re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")


def numbered(text):
    """[(line number, line)] of a text, counted from 1."""
    return list(enumerate(text.splitlines(), 1))


def headings(lines):
    """[(index into lines, level, title)] of the Markdown headings outside fenced code."""
    found, fenced = [], False
    for i, (_, line) in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        m = None if fenced else HEADING_RE.match(line)
        if m:
            found.append((i, len(m.group("hashes")), m.group("title")))
    return found


def section(lines, heads, match):
    """The lines of the first section whose heading satisfies `match(title)` (heading line included, up to the next
    heading of the same or a higher level), or None. `heads`: headings(lines)."""
    for k, (i, level, title) in enumerate(heads):
        if match(title):
            end = next((j for j, lv, _ in heads[k + 1:] if lv <= level), len(lines))
            return lines[i:end]
    return None


@dataclass
class Source:
    path: str            # absolute, normalised path of the record's file
    anchor: str          # section anchor, "" for a whole file
    shown: str           # as the spec writes it

    @property
    def key(self):
        return (self.path, self.anchor)


class Doc:
    """One Markdown file, parsed once: its lines and headings, whether it is a spec, the sources it names."""

    def __init__(self, path, text, config):
        self.path, self.text = path, text
        self.lines = numbered(text)
        self.heads = headings(self.lines)
        self.is_spec = tasklib.spec_status(path, lambda _: text, config=config).word in tasklib.GRILLED_WORDS
        self.sources_line, self.sources = None, None
        for n, line in self.lines:
            m = SOURCES_RE.match(line)
            if m:
                base = os.path.dirname(path)
                self.sources_line, self.sources = n, []
                for item in tasklib.TICK_RE.findall(m.group("rest")):
                    rel, _, anchor = item.partition("#")
                    self.sources.append(Source(os.path.normpath(os.path.join(base, rel)), anchor.lower(), item))
                break
        self._under = {}

    def under(self, heading):
        """The normalised text of the section under `heading` (the first with that title), or None."""
        if heading not in self._under:
            lines = section(self.lines, self.heads, lambda t: t.strip() == heading)
            self._under[heading] = None if lines is None else norm("\n".join(line for _, line in lines[1:]))
        return self._under[heading]


class Run:
    def __init__(self, config, read, names):
        self.config, self.read = config, read
        self.names = [os.path.normpath(os.path.join(config.docs_top, n)) for n in names]
        self.rules = tasklib.rules(config)
        self.task_files = tasklib.tasks_files(config)
        self._docs, self._ids, self._citing = {}, {}, None

    def doc(self, path):
        """The Doc of a file in the version `read` reads, or None when it is not there."""
        path = os.path.abspath(path)
        if path not in self._docs:
            text = self.read(path)
            self._docs[path] = None if text is None else Doc(path, text, self.config)
        return self._docs[path]

    def owner(self, path):
        """The task file whose folder holds `path` most closely (its project's), or None."""
        holding = [t for t in self.task_files
                   if path.startswith(self.config.docs_folder(os.path.dirname(t)) + os.sep)]
        return max(holding, key=len, default=None)

    def ids(self, path):
        """The task IDs of the project holding `path`: its task file and the Done history beside it."""
        tasks = self.owner(path)
        if tasks not in self._ids:
            text = self.read(tasks) if tasks else None
            found = {e.id for e in tasklib.parse_tasks(tasks, text, config=self.config).entries if e.id} if text \
                else set()
            self._ids[tasks] = found | (set(tasklib.history_ids(tasks, self.read, config=self.config)) if tasks
                                        else set())
        return self._ids[tasks]

    def citing(self, source, project):
        """The specs of `project` (its task file) that list `source`."""
        if self._citing is None:
            self._citing = {}
            for path in self.names:
                d = self.doc(path)
                if d is not None and d.is_spec and d.sources:
                    for s in d.sources:
                        self._citing.setdefault(s.key, []).append(d)
        return [d for d in self._citing.get(source.key, []) if self.owner(d.path) == project]

    def id_problem(self, tid, path):
        """Why `tid` is no task of the project holding `path`, or None."""
        m = self.rules.id_re.match(tid)
        if not m or m.group("id") != tid:
            shapes = " or ".join(f"{p}<n>" for p in self.config.prefixes)
            return f"{tid} is no task ID ({shapes})"
        if tid not in self.ids(path):
            return f"no task {tid} in the project's task files"
        return None


def sourced_names(config, staged):
    """The `.md` paths (relative to the root) that hold a `Grilling sources:` line, found by one `git grep`: in the
    index (staged), else in the working tree (new files included, git-ignored ones left out); outside git by reading
    every `.md` below the root. Only these can list a record, so only these are read."""
    where = ("--cached",) if staged else ("--untracked",)
    top = config.docs_top
    r = tasklib.git(top, "grep", "-l", "-z", *where, "-F", "-e", SOURCES, "--", "*.md")
    if r.returncode in (0, 1):
        return [n for n in r.stdout.decode("utf-8", "replace").split("\0") if n]
    found = []
    for folder, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d != ".git"]
        for f in files:
            path = os.path.join(folder, f)
            text = tasklib.read_file(path) if f.endswith(".md") else None
            if text and any(SOURCES_RE.match(line) for line in text.splitlines()):
                found.append(os.path.relpath(path, top))
    return found


def check_staged_specs(config):
    """Pre-commit (R3.10): check_spec over every spec the commit adds or changes, judged in its staged version
    together with the staged records and task files. A commit without a spec checks nothing."""
    changed = tasklib.git_lines(config.root, "diff", "--cached", "--name-only", "--relative", "--diff-filter=ACMR",
                                "-z", "--", "*.md")
    if not changed:
        return []
    run = Run(config, tasklib.git_reader(config.root), sourced_names(config, staged=True))
    return [p for rel in changed for p in check_spec(os.path.join(config.root, rel), run.read, config, run)]


def check_workspace_specs(config):
    """Session start and full mode (R7.26): check_spec over the working-tree specs that already have a
    `Grilling sources:` line; the others wait for their next amendment (R4.15)."""
    names = sourced_names(config, staged=False)
    run = Run(config, tasklib.read_file, names)
    problems = []
    for path in sorted(set(run.names)):
        d = run.doc(path)
        if d is not None and d.is_spec and d.sources is not None:
            problems += check_spec(path, run.read, config, run)
    return problems


def check_spec(spec_path, read, config, run=None, as_spec=False):
    """Every error of one spec and its records; [] for a document that is no spec, unless `as_spec`: a spec whose
    status lies in its tracker entry (W-112) has no `Status:` line."""
    run = run or Run(config, read, sourced_names(config, staged=False))
    spec = run.doc(spec_path)
    if spec is None or not (spec.is_spec or as_spec):
        return []
    fmt = f"format: {tasklib.shown_path(__file__, config.root)}"
    problems = scenario_problems(spec, run)
    if spec.sources is None:
        problems.append(problem(spec.path, 1, f"spec has no `Grilling sources:` line naming its grilling records "
                                              f"(R1.4; {fmt})"))
        return problems
    project = run.owner(spec.path)
    for source in spec.sources:
        record = run.doc(source.path)
        if record is None:
            problems.append(problem(spec.path, spec.sources_line, f"grilling record `{source.shown}` not found"))
            continue
        lines = record.lines
        if source.anchor:
            lines = section(record.lines, record.heads, lambda t: slug(t) == source.anchor)
            if lines is None:
                problems.append(problem(spec.path, spec.sources_line,
                                        f"grilling record `{source.shown}`: no heading with the anchor "
                                        f"#{source.anchor} in {os.path.basename(source.path)}"))
                continue
        specs = run.citing(source, project)
        specs = specs if spec in specs else [spec] + specs
        problems += record_problems(record.path, lines, source, specs, run, fmt)
    return problems


def scenario_problems(spec, run):
    """The problems of the spec's `## Andreas's scenarios` section (R5.17, R7.25): it exists, holds at least one
    list item and exactly one `Owned by: <task>` line naming a task of the project."""
    body = section(spec.lines, spec.heads, lambda t: t.strip() in SCENARIOS_TITLES)
    title = SCENARIOS_TITLES[0]
    if body is None:
        return [problem(spec.path, 1, f"spec has no `## {title}` section: at least one case in Andreas's words on his "
                                      "data, owned by one ticket (R5.17)")]
    problems = []
    at = body[0][0]
    if not any(LIST_ITEM_RE.match(line) for _, line in body[1:]):
        problems.append(problem(spec.path, at, f"`## {title}` has no scenario: write at least one case as a list item "
                                               "(R5.17)"))
    owners = [(n, m.group("id")) for n, line in body[1:] for m in [OWNED_RE.match(line.strip())] if m]
    if len(owners) != 1:
        problems.append(problem(spec.path, at, f"`## {title}` has {len(owners)} `Owned by: <task ID>` lines; exactly "
                                               "one ticket owns the scenarios (R5.17)"))
    for n, tid in owners:
        why = run.id_problem(tid, spec.path)
        if why:
            problems.append(problem(spec.path, n, f"Owned by: {tid}: {why}"))
    return problems


@dataclass
class Point:
    id: str
    text: str
    line: int


def parse_points(lines):
    """(points, duplicates): the record's points in order, and those whose ID came earlier in it."""
    points, duplicates, seen, current = [], [], set(), None
    for n, line in lines:
        m = POINT_RE.match(line)
        if m:
            current = Point(m.group("id"), m.group("text"), n)
            (duplicates if current.id in seen else points).append(current)
            seen.add(current.id)
        elif current and line.strip() and line[:1].isspace() and not line.lstrip().startswith(("- ", "|")):
            current.text += " " + line.strip()
        else:
            current = None
    return points, duplicates


def table_rows(lines):
    """[(line number, cells)] of the Markdown table rows in `lines`, separator rows left out; `\\|` stays in a cell
    as `|`."""
    rows = []
    for n, line in lines:
        if line.lstrip().startswith("|"):
            cells = [c.strip().replace("\\|", "|") for c in CELL_SPLIT_RE.split(line.strip().strip("|"))]
            if not set("".join(cells)) <= set("-: "):
                rows.append((n, cells))
    return rows


def record_problems(path, lines, source, specs, run, fmt):
    """The problems of one record (its lines: the whole file or its section): it has points, unique IDs and an answer
    trace with the four columns, one row per point, each row naming a point with its words and a landing that
    exists."""
    first = lines[0][0] if lines else 1
    points, duplicates = parse_points(lines)
    if not points:
        return [problem(path, first, f"grilling record `{source.shown}` has no points `- **R<round>.<question>** "
                                     f"(topic) text` ({fmt})")]
    problems = [problem(path, p.line, f"point {p.id} is named twice in `{source.shown}`; a point ID is unique within "
                                      "one record (R3.12)") for p in duplicates]
    trace = section(lines, headings(lines), lambda t: t.strip() == TRACE_TITLE)
    header = "| " + " | ".join(TRACE_COLUMNS) + " |"
    if trace is None:
        return problems + [problem(path, first, f"grilling record `{source.shown}` has no `## {TRACE_TITLE}` table "
                                                f"{header} (R2.5; {fmt})")]
    rows = table_rows(trace[1:])
    if not rows or tuple(rows[0][1]) != TRACE_COLUMNS:
        at = rows[0][0] if rows else trace[0][0]
        return problems + [problem(path, at, f"`{TRACE_TITLE}` of `{source.shown}` needs the columns {header} "
                                             f"(R7.23)")]
    by_id = {p.id: p for p in points}
    traced = {}
    for n, cells in rows[1:]:
        pid, words, landed, sentence = (cells + [""] * 4)[:4]
        if pid not in by_id:
            problems.append(problem(path, n, f"trace row names {pid or 'no point'}: no such point in "
                                             f"`{source.shown}`"))
            continue
        traced.setdefault(pid, []).append(n)
        if norm(words) != norm(by_id[pid].text):
            problems.append(problem(path, n, f"{pid}: the row's Andreas's words are not the point's text word for "
                                             f"word (R5.19): \"{norm(by_id[pid].text)}\""))
        why = landing_problem(landed, sentence, specs, run, path)
        if why:
            problems.append(problem(path, n, f"{pid}: {why}"))
    for p in points:
        found = traced.get(p.id, [])
        if not found:
            problems.append(problem(path, p.line, f"{p.id} has no trace row in `{source.shown}`'s {TRACE_TITLE} "
                                                  "(R3.9)"))
        elif len(found) > 1:
            problems.append(problem(path, found[1], f"{p.id} has {len(found)} trace rows; each point lands exactly "
                                                    "once (R3.9)"))
    return problems


def landing_problem(landed, sentence, specs, run, path):
    """Why a row's "Landed in" (and spec sentence) does not hold, or None."""
    m = LANDED_SPEC_RE.match(landed)
    if m:
        heading = m.group("heading").strip()
        having = [d for d in specs if d.under(heading) is not None]
        if not having:
            names = ", ".join(os.path.basename(d.path) for d in specs)
            return f"no heading \"{heading}\" in a spec that lists the record ({names})"
        if not norm(sentence):
            return "the row has no spec sentence; write the exact sentence the point became (R5.19)"
        if not any(norm(sentence) in d.under(heading) for d in having):
            return (f"spec sentence not found word for word under \"{heading}\" in "
                    f"{os.path.basename(having[0].path)}: \"{norm(sentence)}\"")
        return None
    m = LANDED_ID_RE.match(landed)
    if m:
        why = run.id_problem(m.group("id"), path)
        return f"{m.group('kind')} {m.group('id')}: {why}" if why else None
    if landed.startswith("dropped"):
        return None if LANDED_DROPPED_RE.match(landed) else (
            f"\"{landed}\": a dropped point carries Andreas's words, dropped: \"<his words>\" (R2.5)")
    return (f"\"{landed}\" is not a landing; write `spec: <heading>`, `ticket <ID>`, `deferred to <ID>` or "
            "`dropped: \"<Andreas's words>\"`")
