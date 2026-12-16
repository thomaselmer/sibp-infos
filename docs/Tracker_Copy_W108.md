# Tracker copy in `tools/tracker` from ai-workspace `db43822`

**Goal:** paragraph-82b's guard, checker and `task.py` judge like those of ai-workspace, and its rules say so. Today its
copy stands at `48041c6`, so its old false refusals still appear and session start reports the
difference.

What changes for Andreas and Thomas:

- A line over 300 characters, more than 10 Done entries and `[x]` outside Done only warn; nothing is refused for them.
- `task.py reword <id> "<beginning of a line>" "<new text>"` replaces one line of an open entry. Above 5 long lines in
  unfinished entries, session start tells the agent to shorten them; quotes of Andreas and Thomas stay word for word.
- In the tracker folder the guard lets `git pull --ff-only` and a `git push` without force or deletion through;
  the pull only from the remote's tracker branch.
- An agent's push of other work to the remote's branch `tracker`, or a force or deletion there, is refused from every
  checkout: every `task.py` pulls that branch. A person lands tooling there.
- Merges and pushes inside `for`, `if`, groups and behind comments are judged too; a commit message that mentions a
  merge no longer counts as one.
- `task.py` says when an entry already reads so; `add` and `line` refuse a `[spec: grilled …]` marker, which only
  `task.py spec` sets after its check.
- A script counts as a write into the tracker folder only when it names an existing file there.
- The refusal of a spawn for a plain task says that a reviewer or research prompt carries no `Ticket:` line.
- Two guards in one session both judge; the stricter one wins.
- `guard.py` is split into `guard_spawns.py`, `guard_merges.py`, `guard_tracker.py`, `guard_shell.py`, `guard_repos.py`.

**Steps**

- [x] `tools/tracker/` equals `scripts/tracker/` of ai-workspace's `tracker` branch at `db43822`, the five new modules
  included; built on a branch off `tracker` in another worktree and landed by a person, since agents do not write in
  the tracker folder.
- [x] `SOURCE.md`: `Commit` = `db43822`, `Rules commit` = the newest `main` commit of ai-workspace that changed
  `docs/agents.md` (`git log -1 --format=%H main -- docs/agents.md`).
- [x] `docs/agents/issue-tracker.md` follows the new section "Issue tracker" of ai-workspace's `docs/agents.md`: what an
  agent must do, the `task.py` commands with `reword`, what to do after a refusal; the section "What the checker and
  guards refuse" goes, since that stands in the docstrings. Kept: the deciders Andreas and Thomas, the fresh clone, the
  offered install, running the checker by hand, the triage markers, the grilling records (ai-workspace has them in a
  section of their own), the wayfinding operations.
- [x] `AGENTS.md` agrees with it: "no `TASKS.md` line over 300 characters", and the pointer "what the checker and guards
  refuse: `docs/agents/issue-tracker.md`". So does `README.md`: "lines over 300 characters", what the hooks refuse.
- [x] `docs/agents/triage-labels.md`: the sentence that the checker reports `[ready-for-agent]` goes; that check is gone.
- [x] No hook is reinstalled: the installed commands stay valid.

**Done when** the copy's tests pass, `compare.py <ai-workspace> ../paragraph_82b-tracker/tools/tracker` prints nothing,
`check_tasks.py` reports no error, and in the tracker folder `git pull --ff-only` passes while a plain `git pull` is
refused.
