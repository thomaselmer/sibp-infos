# Issue tracker: TASKS.md

Tasks for this repository live in `TASKS.md` (format and rules: "Tasks" in `AGENTS.md`).
There are no GitHub issues or pull requests; skill steps that would open them are skipped and their text is
reported in the chat.

## Where tickets live

- **Branch `tracker`.** Ticket state lies on the branch `tracker` (pushed to `origin`), checked out once in the
  folder `<main checkout>-tracker` beside the main checkout (here: `../paragraph_82b-tracker`). It holds
  `tracker.toml`, `TASKS.md`, `TASKS_Done.md` and the tracker tooling `tools/tracker/`. Working branches (`andreas`,
  `dev`, ticket branches) hold none of them; specs, ticket docs, review docs and grilling records stay there. Every
  session, hook and tool of every worktree reads the one tracker folder, so a status set in any worktree counts
  everywhere at once. "`TASKS.md`" in these rules means the copy in the tracker folder.
- **`task.py` is the only way to change tickets.** Run the tracker folder's copy, e.g. from the main checkout
  `python3 ../paragraph_82b-tracker/tools/tracker/task.py <command>` (commands: `task.py --help`: `add`, `claim`,
  `status`, `spec`, `line`, `move`, `block`, `unblock`, `close`). Each change is checked, committed in the tracker
  folder at once and pushed (offline: pushed with the next change), under a lock, so parallel sessions never lose
  each other's lines. Agents never edit, stage or commit in the tracker folder themselves: the guard refuses it.
  Andreas and Thomas may edit it by hand; `task.py` refuses while such edits are uncommitted and names them: stop
  and tell them.
- **Specs keep no status line.** A spec's status lives in its tracker entry, the entry that owns the spec:
  `[spec: grilled (<where>, <decider> <date>)]`, `[spec: specced — grilled (…)]`, `[spec: ticketed — grilled (…)]`
  (a diagnosis: `[spec: diagnosed (…)]`). Set it with `task.py spec <id> <word> <evidence> --doc <spec path>`; for
  grilled, specced and ticketed it checks the spec's grilling records in the checkout it runs from and refuses when
  they do not hold. A ticket names its spec entry on a line `Spec: T-<n>`; the gate reads that entry, never the
  spec file. Paths in entries are repository paths from the root.
- **A fresh clone** gets the folder with `git worktree add ../<clone>-tracker tracker` from the clone's top level;
  once a local `tracker` branch exists, `task.py` adds a missing folder itself.

## Conventions

- A ticket is one entry `T-<n>` in `TASKS.md`; IDs are sequential and never reused.
- A body longer than a line goes into a document in `docs/`, linked from the entry.
- Triage state is a marker in the entry, e.g. `[needs-info]` (see `triage-labels.md`).
- Stage of a ticket cut from a spec: one status marker (see "Status markers and gate" below).
- Blocking: `Blocked by: T-<n>` in the entry. This is the only form of an edge; "waits for ..." in prose is none.
- Closing: `task.py close <id> "<outcome>"` writes the Done line from "Finishing a task" in `AGENTS.md`.
  Dropping a task is Andreas's decision.
- No line of `TASKS.md` is longer than 300 characters; longer material goes into a linked document
  (`docs/TASKS_Details.md`, one section per task, or the spec where the details already live).

## Claim, close and parent rules

- **Claim.** Claiming a task (`task.py claim <id>`; a spec ticket needs `--route /implement-spec` or
  `/implement`) moves its entry to **In progress** and drops its done blockers from `Blocked by`; it needs no open
  blocker.
- **Close.** Closing a task (`task.py close`) writes the Done line and clears its ID from every `Blocked by`, in
  the same commit. Done entries are the last 10; older ones move to `TASKS_Done.md` beside `TASKS.md`.
- **Parent.** A parent entry (a tracker of several tickets) does not repeat the state of its children (which are
  done, open or blocked); the children's own entries carry it. This is a written rule; the checker does not test it.

## Status markers and gate

A ticket cut from a spec carries one marker after its title, in this order (forward only):

| Marker | Meaning |
| --- | --- |
| `[status: new]` | cut from a spec that is not grilled yet |
| `[status: ready]` | may be started; its spec is grilled |
| `[status: merged <commit> <branch> <date>]` | merged into `<branch>` at `<commit>` |
| `[status: reviewed <review doc> <commit> <date>]` | the merge was reviewed; `<review doc>` is a `.md` file, `<commit>` the commit the review covered |
| `[status: accepted <decider> <commit> <date>]` | accepted by a decider; `<commit>` repeats the reviewed commit |

- Deciders are Andreas and Thomas (`tracker.toml`). `<decider>` is one of them; any other name is refused.
- `ready` or later needs a spec entry that is `grilled` or later, e.g.
  `[spec: grilled (<link>, Andreas 2026-12-08)]`; `ticketed` follows once the tickets are cut. The ticket names
  that entry on a line `Spec: T-<n>` ("Where tickets live" above).
- Spec trackers and plain tasks carry no marker. `[needs-triage]`, `[needs-info]`, `[side-tool]` and the like are
  other markers and stay as they are.
- A status never moves backward, is never removed and never skips the gate. An entry carries at most one status
  marker. `ready-for-agent` is replaced by `[status: ready]` (see `triage-labels.md`).
- **No skipped step.** A status moves one step at a time. The one exception is `ready` → `reviewed` for a ticket
  without an integration branch: it never gets `merged`; its `reviewed` names the ticket branch's tip after the
  review fixes, and it is merged after `accepted`. An entry without an earlier marker starts at `new`, `ready` or
  `merged`. The check cannot see the branch, so it allows `ready` → `reviewed` for every ticket; a ticket with an
  integration branch still goes through `merged`.
- **Diagnosis tickets.** A `/diagnosing-bugs` fix that restores intended behaviour needs no grilled spec: its
  diagnosis doc (`docs/T-<n>_Diagnosis.md`) is the spec the entry names. The doc has a "Fix" section that says
  either "restores intended behaviour" or "needs grilling: <question>"; the second goes the normal grilling and
  spec way. Only after a decider confirms the diagnosis does an agent set the entry that owns the doc to
  `[spec: diagnosed (<where>, <decider> <YYYY-MM-DD>)]` with `task.py spec` (`<where>`: the confirmation, e.g.
  `TASKS.md T-<n>`; the decider's words go into the task entry). Gate, guard and checker accept it like `grilled`.
- **Grilling records.** A spec whose entry is `grilled`, `specced` or `ticketed` names its grilling
  records on a line `Grilling sources:` (backticked paths relative to the spec). Each record has numbered points
  `R<round>.<question><letter>` and ends with `## Answer trace`: one row per point with its text, where it landed
  (`spec: <heading>`, `ticket T-<n>`, `deferred to T-<n>`, `dropped: "<their words>"`) and, for a spec row, the
  spec sentence it became, word for word. The spec has `## Andreas's scenarios` with at least one case and one line
  `Owned by: T-<n>`.
- **Override.** A decider may lift the gate for one ticket with `[override: <decider> <date> "<their words>"]`
  in the entry. It exists only in the decider's own words; agents never write one.
- **Implementer prompts.** A prompt that starts an agent for a ticket carries a line `Ticket: T-<n>`.
- **Review per merge.** After every merge into an integration branch the merged tickets are reviewed
  (`code-review`); once each finding is fixed or listed in the review document as open for a decider, the ticket
  becomes `reviewed`. Only then is the next merge allowed.

## What the checker and guards refuse

All of this is in `tools/tracker/` in the tracker folder, configured by its `tracker.toml`. The hooks are offered:
they are in effect only in a clone that ran the install command (`README.md`); they run the tracker folder's copy.
The checker can be run by hand at any time: `python3 ../paragraph_82b-tracker/tools/tracker/check_tasks.py` prints
one line per problem and is silent when all is well.

- **Checker, errors** (entries under Done are not checked for edges):
  - a `Blocked by:` item that is no ID of `TASKS.md` (typo such as `T84`, backticks, `;` as separator, extra
    words); the list is the rest of its line, split at commas, "&" and "and";
  - a task blocked by itself; a blocker that is done (also only in `TASKS_Done.md`) or does not exist;
  - an entry under **In progress** whose blocker is still open;
  - a duplicate ID, also against `TASKS_Done.md`; more than 10 Done entries; a line over 300 characters; an
    `[x]` entry outside Done;
  - a malformed marker: unknown status word, wrong evidence, status written without `status:`, a second status
    marker, a name outside the deciders in `accepted` or `override`.
- **Checker, warning:** a ticket marked `ready` or later whose spec is missing, not found or not grilled (or
  diagnosed); an entry with an override gets none, nor does a done ticket.
- **Ticket changes** (`task.py`, the same rules as the pre-commit check): a change that brings in a checker error is
  refused, and so is a status that moves backward or skips a step, a status marker that is removed, and a move to
  `ready` or later whose spec entry is not grilled, unless the entry carries a valid override. Deleting a whole
  entry is allowed. `task.py spec` refuses `grilled`, `specced` or `ticketed` when the spec's grilling records do
  not hold up (`tools/tracker/grilling.py`): no `Grilling sources:` line, a record missing or without points or
  trace, a point with no or several trace rows, a row whose point, words, target or spec sentence do not match, a
  drop without a quote, or the scenarios section, a case or its owner missing.
- **Pre-commit check** (the install writes it into the clone's shared hooks folder, so every worktree has it):
  refuses a commit on a working branch that adds or changes `TASKS.md` or `TASKS_Done.md`
  (`git restore --staged <path>` takes it out again); removing an old copy passes.
- **Session-start check:** reports every checker problem as a warning, one line per not-grilled spec; refuses
  nothing. Grilling records are warned about only for specs that already have a `Grilling sources:` line; the
  others are checked at their next change.
- **Spawn guard** (before an agent starts): refused when the prompt's `Ticket: T-<n>` names a ticket that is not
  `ready` or later, whose spec is not grilled, that is a plain task, or that is not found in exactly one
  `TASKS.md`; an override lifts it. Prompts without a `Ticket:` line pass. The refusal says to report to Andreas
  or Thomas. It reads the ticket, its blockers and its spec entry in the tracker folder, so it judges the same
  state from every worktree.
- **Tracker writes:** the guard refuses an agent's edit-tool write to any file in the tracker folder and a shell
  write into it: also `touch`, `ln`, `patch`, discarding `git checkout|restore|stash`, and every git call there that
  changes its files, index or branches (`add`, `commit`, `merge`, `rebase`, `push`, `reset --hard`, `clean`, …), also
  through `-C`, `--work-tree` or a `cd` inside `( … )`. Reading calls pass (`status`, `log`, `diff`, `show`,
  `fetch`, `branch --show-current`, `worktree list` and the like).
- **Merge guard** (on shell commands running `git merge`): refused while a ticket is `merged` on the branch
  merged into, or on the branch merged in, and not yet `reviewed`. A directory or branch the guard cannot work
  out is refused; run the merge from the repository directory. There is no override; the way forward is the
  review. `git merge --abort`, `--help` and `git pull` are not guarded, and neither are merges a person runs in
  a terminal.
- A broken guard denies and says so, except a shell command that is not a recognised merge: that passes with the
  message "internal error, command passed". Do not work around it; report it to Andreas.

## When a skill says "publish to the issue tracker"

Add an entry under **Open** with `task.py add T- "<text>"`; put a longer body into `docs/<Title>.md` on your working
branch and link it.

## When a skill says "fetch the relevant ticket"

Read the entry in `TASKS.md` in the tracker folder and the documents it links (on your working branch).

## Wayfinding operations

Used by `/wayfinder`.

- **Map**: a document `docs/<effort>.md` (Notes / Decisions so far / Fog), linked from one task entry.
- **Child ticket**: one task entry per question, with `[wayfinder:<type>]` (research, prototype, grilling, task)
  and `Map: docs/<effort>.md`.
- **Blocking**: `Blocked by: T-<n>, T-<n>`; unblocked when every listed task is done.
- **Frontier**: open, unblocked, unclaimed child entries; the lowest ID wins.
- **Claim**: move the entry to **In progress** before any work.
- **Resolve**: write the answer into the map under "Decisions so far" and close the entry with a Done line.
