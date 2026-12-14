"""`task.py migrate` (W-115): move a repository's ticket state onto the branch `tracker` in one step.

The checkout task.py is run from must be clean in every file the step touches. The step:
1. plans the tracker branch: `tracker.toml`, the task files and their Done histories as committed, and the tracker
   tooling (the tracked files of the folder this script lives in, which must lie in the checkout), and a `.gitignore`
   for the byte code the hooks leave beside the tooling (it would count as an uncommitted hand edit);
2. turns spec status lines into spec entries: every open spec ticket (status marker) whose spec (tasklib.spec_for) is
   an existing `.md` document with a gate status gets `Spec: <ID>`, the ID of the spec's owning entry (in the same
   task file or its Done history, no status marker, a backticked path to the spec; of several, the one every ticket
   names by ID); the owner gets a line
   `[spec: <word> — <evidence>]` (grilled and diagnosed: `[spec: <evidence>]`) right after its title; the spec loses
   its status clause (`Status:` up to the evidence and the separator after it; the rest of the paragraph stays);
3. creates the orphan branch `tracker` from the plan and checks it out in `<main checkout>-tracker`;
4. commits on the working branch: the task files, Done histories and tooling removed, the specs edited;
5. pushes `tracker` to `origin` when the repository has one (offline: a note, the next task.py change pushes it);
6. says to reinstall the hooks from the tracker folder's tooling: hooks installed before may name the removed copy.
A refusal changes nothing: the checks come before step 3, and a failure in steps 3 and 4 is undone.
"""
import os
import re

import tasklib
from tasklib import TRACKER_BRANCH


class Refusal(Exception):
    """A reason to refuse; nothing has been changed."""


one_line = tasklib.one_line


def git_ok(top, *args, input=None, env=None):
    """Stdout of a git command in `top`; raises Refusal naming it when it fails."""
    done = tasklib.git(top, *args, text=True, input=input, env=env)
    if done.returncode != 0:
        raise Refusal(f"git {args[0]} failed: {one_line(done.stderr)}")
    return done.stdout


def rel_of(top, path):
    return os.path.relpath(os.path.realpath(path), top).replace(os.sep, "/")


TRACKER_IGNORE = "__pycache__/\n"    # byte code the hooks leave beside the tooling is no hand edit (W-116)


def plan(config, top):
    """{repository path: text} of the tracker branch, {path: text} of the edited specs, [paths] the working branch
    drops, [messages]."""
    tooling = rel_of(top, os.path.dirname(os.path.abspath(__file__)))
    if tooling.startswith(".."):
        raise Refusal(f"run the task.py of the repository's own tracker tooling: {tooling} lies outside {top}")
    tooling_files = git_ok(top, "ls-files", "-z", "--", tooling).split("\0")
    tooling_files = [p for p in tooling_files if p]
    if not tooling_files:
        raise Refusal(f"the tracker tooling {tooling} is not committed")
    task_paths = []
    for path in tasklib.tasks_files(config):
        task_paths.append(path)
        history = tasklib.done_history_path(path)
        if os.path.isfile(history):
            task_paths.append(history)
    config_path = os.path.join(config.root, tasklib.CONFIG_FILE)
    refuse_unclean(top, [config_path, *task_paths], "all")
    refuse_unclean(top, [os.path.join(top, tooling)], "no")       # untracked files there do not move
    texts = {p: tasklib.read_file(p) for p in [config_path, *task_paths]}
    edited, specs, messages = spec_moves(config, texts)
    if specs:
        refuse_unclean(top, list(specs), "all")
    tracker = {rel_of(top, p): edited.get(p, text) for p, text in texts.items()}
    for p in tooling_files:
        tracker[p] = None                   # taken from HEAD as it is
    tracker[".gitignore"] = TRACKER_IGNORE
    return (tracker, {rel_of(top, p): text for p, text in specs.items()},
            [rel_of(top, p) for p in task_paths] + tooling_files, messages)


GRILLED_LEADS = ("grilled", tasklib.DIAGNOSED_WORD)   # words whose evidence starts with the word itself


def spec_moves(config, texts):
    """({task file or Done history: new text}, {spec path: new text}, [messages]) of the spec status lines moved
    into spec entries (module doc, step 2). `texts`: path -> text of the task files and Done histories."""
    tickets = []                            # (task file, entry, Spec) of every ticket naming a spec with a gate status
    for path in tasklib.tasks_files(config):
        tf = tasklib.parse_tasks(path, texts[path], config=config)
        for e in tf.entries:
            if e.status is None or e.spec_ref is not None:
                continue
            spec = tasklib.spec_for(tf, e)
            if spec is not None and spec.found and spec.path.endswith(".md") and spec.passes_gate:
                tickets.append((path, e, spec))
    moved = {spec.path for _, e, spec in tickets if not tasklib.is_done(e)}    # only specs of open tickets move
    found = {}                              # (task file, spec path) -> (Spec, [ticket entries]), done ones too
    for path, e, spec in tickets:
        if spec.path in moved:
            found.setdefault((path, spec.path), (spec, []))[1].append(e)
    inserts = {}                            # path -> [(index into its lines, line)]
    specs, owners, messages = {}, {}, []
    for (path, spec_path), (spec, named) in found.items():
        owner_path, owner = owner_of(config, path, texts, spec_path, named)
        if owner.spec is None:
            word = spec.word
            marker = f"[spec: {spec.evidence}]" if word in GRILLED_LEADS else f"[spec: {word} — {spec.evidence}]"
            inserts.setdefault(owner_path, []).append((owner.line, f"  {marker}\n"))
        for t in named:
            inserts.setdefault(path, []).append((t.lines[-1][0], f"  Spec: {owner.id}\n"))
        owners.setdefault(spec_path, (spec, []))[1].append(owner.id)
    edited = {}
    for path, items in inserts.items():
        lines = texts[path].splitlines(keepends=True)
        for at, line in sorted(items, key=lambda i: i[0], reverse=True):
            lines.insert(at, line)
        edited[path] = "".join(lines)
    for spec_path, (spec, ids) in owners.items():
        specs[spec_path] = without_status(tasklib.read_file(spec_path), spec)
        messages.append(f"edited the spec {os.path.relpath(spec_path, config.root)} (status now in "
                        f"{', '.join(dict.fromkeys(ids))})")
    check_gates(config, texts, edited, found)
    return edited, specs, messages


def owner_of(config, path, texts, spec_path, tickets):
    """(file, entry) of the spec's owning entry: in the task file `path` or its Done history, no status marker, a
    backticked path to the spec; of several, the one every ticket names by ID. Refuses none or several."""
    base = config.docs_folder(os.path.dirname(path))
    candidates = []
    history = tasklib.done_history_path(path)
    for where in (path, history):
        if texts.get(where) is None:
            continue
        for e in tasklib.parse_tasks(where, texts[where], config=config).entries:
            shown = {os.path.normpath(os.path.join(base, rel)) for _, text in e.lines
                     for rel in tasklib.TICK_RE.findall(text)}
            if e.status is None and spec_path in shown:
                candidates.append((where, e))
    if len(candidates) > 1:                 # a parent the tickets name by ID wins over its slices (W-116; paragraph_82b T-21)
        named = [(w, e) for w, e in candidates if all(names_id(t, e.id) for t in tickets)]
        candidates = named if len(named) == 1 else candidates
    rel = os.path.relpath(spec_path, config.root)
    ids = ", ".join(t.id for t in tickets)
    if not candidates:
        raise Refusal(f"spec {rel} (of {ids}) has no owning entry in {os.path.relpath(path, config.root)}: an entry "
                      f"without a status marker that shows `{os.path.relpath(spec_path, base)}`; add one first")
    if len(candidates) > 1:
        raise Refusal(f"spec {rel} (of {ids}) has several owning entries: "
                      f"{', '.join(e.id for _, e in candidates)}; leave the spec's path in one of them")
    return candidates[0]


def names_id(entry, id_):
    """Whether one of the entry's lines names the ID `id_` (as a whole word)."""
    pattern = re.compile(rf"(?<![\w-]){re.escape(id_)}(?![\w-])")
    return any(pattern.search(text) for _, text in entry.lines)


SEPARATOR_RE = re.compile(r"\s*[.;,]?[ \t]*\n?")


def without_status(text, spec):
    """The spec's text without its status clause: from `Status:` through the evidence and the separator after it;
    the rest of its paragraph stays (first letter capitalised), an emptied paragraph is dropped."""
    lines = text.splitlines(keepends=True)
    i = next(i for i, line in enumerate(lines[:tasklib.HEADER_LINES]) if line.startswith("Status:"))
    j = i + 1
    while j < len(lines) and lines[j].strip():
        j += 1
    paragraph = "".join(lines[i:j])
    end = paragraph.find(spec.evidence) + len(spec.evidence)
    rest = paragraph[SEPARATOR_RE.match(paragraph, end).end():]
    if not rest.strip():
        if j < len(lines) and not lines[j].strip() and (i == 0 or not lines[i - 1].strip()):
            j += 1                          # no double blank line where the paragraph was
        return "".join(lines[:i] + lines[j:])
    rest = rest[:1].upper() + rest[1:]
    return "".join(lines[:i]) + rest + ("" if rest.endswith("\n") else "\n") + "".join(lines[j:])


def check_gates(config, texts, edited, found):
    """Refuse unless every ticket moved passes the spec gate by its spec entry in the new texts."""
    def read(path):
        return edited.get(path, texts.get(path)) if path in texts else tasklib.read_file(path)

    for (path, _), (_, tickets) in found.items():
        tf = tasklib.parse_tasks(path, read(path), config=config)
        for t in tickets:
            entry = next(e for e in tf.entries if e.id == t.id and e.line >= t.line)  # lines only move down
            gate = tasklib.spec_gate(tf, entry, read)
            if gate is not None:
                raise Refusal(f"{t.id}: after the move its spec gate fails: {gate.reason}")


def refuse_unclean(top, paths, untracked):
    status = git_ok(top, "status", "--porcelain=v1", f"--untracked-files={untracked}", "--", *paths)
    if status.strip():
        named = "; ".join(line[3:] for line in status.splitlines())
        raise Refusal(f"uncommitted edits in files the migration moves: {named}; commit or drop them first")


def tracker_commit(top, texts):
    """The root commit (no parent) holding `texts` (None: the file as in HEAD), written without touching the index
    or the working tree."""
    index = os.path.join(git_ok(top, "rev-parse", "--path-format=absolute", "--git-dir").strip(),
                         "migrate-tracker.index")
    if os.path.exists(index):
        os.remove(index)
    lines = []
    for rel, text in sorted(texts.items()):
        if text is None:
            mode, kind, blob = git_ok(top, "ls-tree", "HEAD", "--", rel).split("\t")[0].split()
        else:
            mode, blob = "100644", git_ok(top, "hash-object", "-w", "--stdin", input=text).strip()
        lines.append(f"{mode} {blob}\t{rel}\n")
    env_index = {"GIT_INDEX_FILE": index}
    try:
        git_ok(top, "update-index", "--add", "--index-info", input="".join(lines), env=env_index)
        tree = git_ok(top, "write-tree", env=env_index).strip()
    finally:
        if os.path.exists(index):
            os.remove(index)
    return git_ok(top, "commit-tree", tree, "-m", "Ticket state on branch tracker").strip()


def commit_removal(top, specs, dropped):
    """Commit on the working branch: `dropped` removed, the edited `specs` ({path: text}) written. A failed commit
    puts every file back as in HEAD and refuses."""
    try:
        git_ok(top, "rm", "-q", "--", *dropped)
        for rel, text in specs.items():
            with open(os.path.join(top, rel), "w", encoding="utf-8") as f:
                f.write(text)
        if specs:
            git_ok(top, "add", "--", *specs)
        git_ok(top, "commit", "-q", "-m", "Move ticket state and tracker tooling to branch tracker")
    except (Refusal, OSError) as e:
        tasklib.git(top, "reset", "-q", "--", *dropped, *specs)
        tasklib.git(top, "checkout", "-q", "HEAD", "--", *dropped, *specs)
        raise Refusal(f"git could not commit the migration on the working branch, nothing changed: {e}") from None


def migrate(config, sync_of):
    """Run the migration of the checkout holding `config.root`; returns the messages. `sync_of(folder)`: the Sync of
    the tracker folder (task.Sync.of), whose push sends the new branch."""
    top = tasklib.find_up(os.path.realpath(config.root), ".git", os.path.exists)
    if top is None or tasklib.git_folders(top) is None:
        raise Refusal(f"{config.root} is not inside a git repository")
    refs = git_ok(top, "for-each-ref", "--format=%(refname)", f"refs/heads/{TRACKER_BRANCH}",
                  f"refs/remotes/*/{TRACKER_BRANCH}").split()
    if refs:
        raise Refusal(f"already migrated: the repository has a branch {TRACKER_BRANCH} ({', '.join(refs)})")
    folder = (tasklib.main_checkout(top) or top) + "-tracker"
    if os.path.lexists(folder):
        raise Refusal(f"{folder} already exists; move it away first")
    texts, specs, dropped, messages = plan(config, top)
    commit = tracker_commit(top, texts)
    # The tracker branch and folder come first: a failure after them is undone below, so a refusal leaves the
    # repository as it was and the command can run again.
    git_ok(top, "update-ref", f"refs/heads/{TRACKER_BRANCH}", commit, "")
    try:
        git_ok(top, "worktree", "add", "-q", folder, TRACKER_BRANCH)
        commit_removal(top, specs, dropped)
    except Refusal:
        if os.path.lexists(folder):
            tasklib.git(top, "worktree", "remove", "--force", folder)
        tasklib.git(top, "update-ref", "-d", f"refs/heads/{TRACKER_BRANCH}", commit)
        raise
    messages += [f"committed the removal on {git_ok(top, 'rev-parse', '--abbrev-ref', 'HEAD').strip()}",
                 f"created the tracker folder {folder}"]
    install = os.path.join(folder, rel_of(top, os.path.dirname(os.path.abspath(__file__))), "install.py")
    messages.append(f"reinstall the hooks from the tracker folder: python3 {install} {top}")
    sync = sync_of(folder)
    if sync is not None:
        notes = sync.push()
        messages += notes or [f"pushed {TRACKER_BRANCH} to {sync.name}"]
    return messages
