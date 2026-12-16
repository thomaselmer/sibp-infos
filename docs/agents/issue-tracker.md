# Issue tracker: TASKS.md

What an agent does with tickets (starting and finishing a task: "Tasks" in `AGENTS.md`). How the guard, the checker and
`task.py` decide stands in the docstrings of `tools/tracker/` in the tracker folder; their messages name the way
forward. There are no GitHub issues or pull requests: skip the skill steps that open them and report their text in the
chat.

## Where tickets live

- Ticket state lies on the branch `tracker` (pushed to `origin`), checked out once in the folder
  `<main checkout>-tracker` beside the main checkout (here: `../paragraph_82b-tracker`): `tracker.toml`, `TASKS.md`,
  `TASKS_Done.md` and the tracker tooling `tools/tracker/`. "`TASKS.md`" in these rules means that copy; a status set
  there counts in every worktree at once.
- Working branches (`andreas`, `dev`, ticket branches) hold specs, ticket docs, review docs and grilling records, no
  task files.
- A ticket is one entry `T-<n>` in `TASKS.md`. IDs are sequential and never reused. Paths in entries are repository
  paths from the root.
- Keep each line of an entry within 300 characters; a body longer than a line goes into a document in `docs/`
  (`docs/TASKS_Details.md`, one section per task, or the spec where the details already live), linked from the entry.
- The tracker folder changes only through `task.py`. Reading commands pass there; bring it up to date with
  `git pull --ff-only`; `git push` (without force) sends commits an earlier `task.py` could not push.
- Only `task.py`, Andreas and Thomas bring commits to the remote's branch `tracker`: every session's `task.py` pulls it,
  tooling included. Push your own work to its own branch, from every checkout; a dry run passes.
- Andreas and Thomas may edit the tracker by hand, and they land branches of tracker tooling there; an agent builds
  those on a branch off `tracker` in another worktree.
- **A fresh clone** gets the folder with `git worktree add ../<clone>-tracker tracker` from the clone's top level;
  once a local `tracker` branch exists, `task.py` adds a missing folder itself.
- **The hooks are offered:** they are in effect only in a clone that ran the install command (`README.md`); they run
  the tracker folder's copy. Without them the rules here apply all the same.
- **Check by hand** at any time: `python3 ../paragraph_82b-tracker/tools/tracker/check_tasks.py` prints one line per
  problem and is silent when all is well.

## Reading tickets

From the tracker folder:

- **In progress** and **Blocked** (everything above **Open**): `sed '/^## Open/,$d' TASKS.md`.
- One entry, older Done entries included: `grep -n -w '<ID>' TASKS*.md` (`-w`: `T-14` must not match `T-140`); a topic:
  `grep -n -i '<topic>' TASKS*.md`. Then read the lines around the hit: an entry's indented lines belong to it.

## Changing tickets: `task.py`

From the main checkout: `python3 ../paragraph_82b-tracker/tools/tracker/task.py <command>`. Each command checks its
change, commits it and pushes it (offline: with the next change), under a lock, so parallel sessions never lose each
other's lines.

| Command | Does |
| --- | --- |
| `add T- "<text>"` | new entry with the next free ID in **Open** (`--section Blocked`; `--line "<text>"` per indented line) |
| `claim <id> [--route /implement\|/implement-spec]` | to **In progress** with the start date, done blockers dropped from `Blocked by:`; a ticket with a status marker needs its route, a plain task takes none |
| `status <id> <word> [evidence]` | sets the status marker |
| `spec <id> <word> [evidence] [--doc <spec>]` | sets the spec marker |
| `line <id> "<text>"` | adds an indented line; a `Next:` line replaces the old one |
| `reword <id> "<beginning of a line>" "<new text>"` | replaces that one line of an open entry; on the title line only the title text |
| `block` / `unblock <id> <blocker>...` | changes the `Blocked by:` list |
| `move <id> <section>` | between **Open**, **Blocked** and, once claimed, **In progress** |
| `close <id> "<outcome>" [--also <id> "<outcome>"]` | writes the Done line, moves the oldest Done entries to `TASKS_Done.md`, takes the ID out of every `Blocked by:` |

- A `warning:` line means the change is saved, a `note:` line that it is saved but not pushed yet: go on, do not repeat
  the command. A note that names a conflict ("change the same lines") goes to Andreas or Thomas at once: the next
  command would be refused.
- When session start asks to shorten long lines, do it with `reword`: every quote of Andreas and Thomas stays word for
  word, every decision stays; longer material may move into a linked doc.

## Ticket flow

**Plain task:** no status marker, no route; done in the main session, never by a spawned implementer. An entry that owns
a spec carries neither, only its spec marker.

**Spec ticket:** cut from a spec; a line `Spec: T-<n>` names the entry that owns the spec, and one status marker stands
after its title. The first marker is `new`, `ready` or `merged`; from there it moves forward only, one step at a time:

| Marker | Set when |
| --- | --- |
| `[status: new]` | its spec is not grilled yet |
| `[status: ready]` | its spec entry is `grilled` or later, or `diagnosed` |
| `[status: merged <commit> <branch> <date>]` | merged into the integration branch |
| `[status: reviewed <review doc> <commit> <date>]` | reviewed, every finding fixed or listed ("Review per merge") |
| `[status: accepted <decider> <commit> <date>]` | a decider accepted it; `<commit>` is the reviewed one |

- `<commit>` (short or full hash) is the commit the review covered, after the review fixes: the tip of the integration
  branch, or of the ticket branch when there is none.
- A ticket without an integration branch goes from `ready` straight to `reviewed` and is merged after `accepted`. Every
  other ticket goes through `merged`; no check sees a skipped `merged`.
- **Spec marker.** A spec's status stands only in the entry that owns the spec, never in the document:
  `[spec: new]`, `[spec: grilled (<where>, <decider> <date>)]`, `[spec: specced — grilled (…)]`,
  `[spec: ticketed — grilled (…)]`, `[spec: diagnosed (<where>, <decider> <date>)]`. `grilled`, `specced` and
  `ticketed` need `--doc <spec>`, a path the entry shows: the spec's grilling records are checked in the checkout you
  run the command from.
- **Blocking.** `Blocked by: T-<n>, T-<n>`, separated by commas, "&" or "and"; "waits for …" in prose blocks nothing. A
  ticket is claimed only when every blocker is finished: done, or for a spec ticket also `reviewed` or `accepted`.
- **Parent.** A parent entry does not repeat the state of its children (which are done, open or blocked); their own
  entries carry it.
- **Deciders** are Andreas and Thomas (`tracker.toml`). Only a decider's own words make an override,
  `[override: <decider> <date> "<their words>"]`; agents never write one. It lifts the status, spec and spawn checks of
  its entry, never a merge check. Dropping a task is Andreas's decision.
- **Spawns.** An implementer's prompt carries a line `Ticket: T-<n>`, and only for a ticket that is `ready` or later
  with finished blockers. A reviewer or research prompt carries none, not even a quoted one: every such line in a prompt
  counts. In Codex no check reads that line: look up the ticket's status yourself.
- Other markers (`[needs-triage]`, `[needs-info]`, `[side-tool]`, see `triage-labels.md`) may stand beside these.

## Diagnosis tickets

A `/diagnosing-bugs` fix that restores intended behaviour needs no grilled spec:

1. The diagnosis doc (`docs/T-<n>_Diagnosis.md`) ends its "Fix" section with "restores intended behaviour" or "needs
   grilling: <question>"; the second goes the normal grilling and spec way.
2. After a decider confirms the diagnosis, record their words in the task entry and set
   `task.py spec <id> diagnosed "(<where>, <decider> <date>)"` on the entry that owns the doc (`<where>`: the
   confirmation, e.g. `TASKS.md T-<n>`).
3. The ticket names that entry with `Spec: T-<n>`.

## Grilling records

A spec whose entry is `grilled`, `specced` or `ticketed` names its grilling records on a line `Grilling sources:`
(backticked paths relative to the spec). `task.py spec … --doc <spec>` checks them (`tools/tracker/grilling.py`).

- Each record has numbered points `R<round>.<question><letter>` and ends with `## Answer trace`: one row per point with
  its text, where it landed (`spec: <heading>`, `ticket T-<n>`, `deferred to T-<n>`, `dropped: "<their words>"`) and,
  for a spec row, the spec sentence it became, word for word.
- The spec has `## Andreas's scenarios` with at least one case and one line `Owned by: T-<n>`.

## Review per merge

- After every merge into an integration branch the merged tickets are reviewed (`code-review`), before the next merge.
- The ticket becomes `reviewed` once each finding is fixed or listed in the review document as open for a decider.
- A commit for a ticket names it at the start of its subject (`T-104: …`). Commits added after the review need a review
  of their own before the branch is merged.
- Run `git merge` from the repository directory, with literal paths and branch names; fetch, switch or create a branch
  in a command before it. Merges have no override. No check covers a `git pull` outside the tracker folder or a
  person's own merges in a terminal.

## After a refusal

Read the whole message: it names the rule and the way forward. Two messages at once come from two repositories' guards;
satisfy both. Take the way the message names or tell the person you work for, never another tool, path or script around
it.

| Refused | Do |
| --- | --- |
| Spawn: plain task | a reviewer or research prompt: leave the `Ticket:` line out; an implementer: do the task in the main session |
| Spawn: ticket not `ready`, spec not grilled, blocker open | tell Andreas or Thomas what is missing |
| Merge: a ticket is `merged`, not `reviewed` | finish its review, set `reviewed`, then merge |
| Merge: commits the review did not cover | review them, set the marker to the reviewed commit and date (an `accepted` ticket is accepted again by a decider), then merge |
| Merge: directory or branch unknown | run it again from the repository directory, without variables or `cd -` |
| Write into the tracker folder | use the `task.py` command for the change; a script that only reads there writes its output in a separate command |
| Push: other work to the remote's branch `tracker`, or a force or deletion there | leave the work on its own branch and ask Andreas or Thomas to land it |
| `task.py`: "nothing to change" or "already reads so" | the entry is already as you want it: go on |
| `task.py`: uncommitted edits in the tracker folder | they are Andreas's or Thomas's: stop and tell them which ones it names |
| `task.py`: conflict with the remote | tell Andreas or Thomas, with the git commands it names; the guard refuses them to agents |
| `task.py`: any other reason | nothing was changed; correct what it names and run it again |
| Commit: task file on a working branch | `git restore --staged <path>`, then make the change with `task.py` |
| A guard's internal error | report it to Andreas |

## When a skill says "publish to the issue tracker"

Add an entry under **Open** with `task.py add T- "<text>"`; put a longer body into `docs/<Title>.md` on your working
branch and link it. Tickets cut from a spec get `[status: ready]`, or `[status: new]` while the spec is not grilled.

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
