# Tracker takeover — spec (T-67)

Status: ticketed — grilled (docs/Tracker_Takeover.md#decisions, Andreas 2026-12-08). Tickets T-83, T-84 below.
Tracked as T-67 in `TASKS.md`; decided in
ADR-paragraph-82b-0010.

## Decisions

Grilling with Andreas, 2026-12-07/08:

1. The hooks are only offered: nothing of the install is committed for everyone; whoever wants them runs the install
   command once (Andreas: "1 only offered").
2. `README.md` gets a short entry about the install command (Andreas: "2 make a little readme entry").
3. Task entries over 300 characters move their details into `docs/TASKS_Details.md` (one section per task), or only
   link their spec where the details already live there (Andreas: "3 yes").
4. One branch, in this order: copy the tooling, migrate the task list until the checker is clean, write the rules
   text and the README entry; nothing installed into the repository; merge and push only on Andreas's word
   (Andreas: "4 yes").
5. The claim, close and parent rules go in full into `docs/agents/issue-tracker.md`, the core rules and a pointer into
   `AGENTS.md` (Andreas: "5 yes").
6. An offered install writes only personal or git-ignored files, the pre-commit hook into the clone's shared hooks
   folder so every worktree has it (Andreas: "6 yes"). Built in Andreas's own tooling before this is merged.
7. Andreas's global guard judges a checkout where this repository's own guard is not installed, with this
   repository's config, so a fresh worktree is never unjudged (Andreas: "7 yes"). Built in his own tooling before
   this is merged.
8. `Grouping_and_Classification.md`, `Waiting_Changes.md`, `Corrections_as_Data.md` and
   `Processing_Page_Redesign.md` were grilled with Andreas and get `Status: ticketed` (Andreas: "8 yes all four").
9. T-54 to T-58, T-65, T-66 and T-70 get `[status: ready]`; T-21, T-46 and T-61 track specs and carry no marker;
   T-72 becomes a plain task; `[side-tool]` stays (Andreas: "9 yes").
10. The edges in `TASKS.md` are the truth; the ticket docs stay as history (Andreas: "10 yes").
11. `ready-for-agent` in `docs/agents/triage-labels.md` points to the status markers (Andreas: "11 yes").

## Problem Statement

Nothing checks this repository's task list. T-52 kept `Blocked by: T-47` after T-47 was done, its parent repeated the
stale condition, and work started on tickets still under **Open**. Tickets are marked `[ready-for-agent]` whether or
not their spec was grilled, and nothing stops an agent from starting a ticket that is not ready or from merging before
a review. Andreas's own tooling checks all of this, but people here have no access to it (ADR-paragraph-82b-0001).

## Solution

The repository carries its own copy of the tracker checks and guards in `tools/tracker/`, configured by a
`tracker.toml` at the top level (task file `TASKS.md` with `T-` IDs, deciders Andreas and Thomas, offered install). The
task list and the specs are brought into the shape the checker expects, the rules for claiming, closing and parents
are written down, and `README.md` tells people how to switch the hooks on for their clone.

## User Stories

1. As a person working here, I want the task list checked for stale or missing `Blocked by` edges, so that the list
   shows the true state.
2. As a person working here, I want a commit refused that leaves a done task in a `Blocked by`, so that closing a task
   clears its edges.
3. As a person working here, I want a task under **In progress** with an open blocker reported, so that nobody starts
   work whose prerequisites are missing.
4. As a person working here, I want each ticket to carry one status marker, so that its stage (new, ready, merged,
   reviewed, accepted) is visible.
5. As a person working here, I want a ticket marked ready only when its spec says it was grilled, so that agents do not
   build unsettled work.
6. As Andreas or Thomas, I want to accept a ticket or write an override under my own name, so that both deciders count.
7. As a person working here, I want a name outside the deciders refused in markers, so that only deciders decide.
8. As an agent, I want a spawn for a ticket that is not ready refused, so that I report to a decider instead of
   building.
9. As an agent, I want a merge refused while a merged ticket on the branch is not reviewed, so that every merge is
   reviewed before the next.
10. As a person working here, I want the guard's messages to name this repository and its deciders, so that I know whom
    to ask.
11. As a person working here, I want the hooks only offered, so that my setup changes only when I choose.
12. As a person working here, I want one install command described in `README.md`, so that I can switch the hooks on.
13. As a person working here, I want the install to write only files git ignores, so that I never commit my setup by
    accident.
14. As a person working here, I want the pre-commit check in every worktree of my clone after one install, so that
    agent worktrees are checked too.
15. As a Codex user, I want the install to tell me to trust the hooks with `/hooks`, so that I know why they do not run
    yet.
16. As a person working here, I want the claim, close and parent rules written in `docs/agents/issue-tracker.md` and the
    core of them in `AGENTS.md`, so that I know them without reading the checker.
17. As a person working here, I want `ready-for-agent` explained as replaced by the status markers, so that old texts
    still make sense.
18. As a person working here, I want long task details in `docs/TASKS_Details.md` or the spec, so that `TASKS.md` stays
    a short progress list.
19. As a person working here, I want the edges in `TASKS.md` to be the truth, so that ticket docs need no upkeep.
20. As Andreas, I want `SOURCE.md` in the copy to record its origin, commit and kept differences, so that my sessions
    can compare the copy with my tooling.
21. As a person working here, I want the copy's tests to run inside `tools/tracker/`, so that I can verify it without
    anything outside this repository.
22. As Andreas, I want the specs of open tickets to carry `Status: ticketed` with the grilled evidence, so that their
    tickets pass the status gate.
23. As Andreas, I want trackers (T-21, T-46, T-61) and plain tasks (T-72) without a status marker, so that only
    tickets cut from a spec carry one.
24. As Andreas, I want nothing merged into `andreas` or pushed before I say so, so that the switch-over is my call.

## Implementation Decisions

- **Copy**: `tools/tracker/` is a 1:1 copy of Andreas's tracker folder at a pushed commit; `SOURCE.md` inside it holds
  origin, commit, the rules file and section to compare, and an empty kept-differences list. No file in the copy is
  edited here; a needed change goes back to the origin first.
- **Config**: `tracker.toml` at the top level: name `paragraph-82b`, deciders Andreas and Thomas, one task file
  `TASKS.md` with prefix `T-`, install mode offered.
- **Task list**: markers and edges as in decisions 9 and 10; long entries as in decision 3; the checker of the copy
  (full mode) reports no error on the result.
- **Specs**: the four specs of decision 8 get a first-lines status line `Status: ticketed — grilled (<the spec>,
  Andreas 2026-12-08)`; in `Corrections_as_Data.md` the per-ticket `Status: ready-for-agent` lines follow the status
  markers in `TASKS.md` (the marker there is the truth).
- **Rules text**: `docs/agents/issue-tracker.md` gets the status markers, the gate, overrides by deciders, claim (move
  to **In progress**, drop done blockers, no open ones), close (clear the ID from every `Blocked by`), parent (does not
  repeat its children's state), and what the checker and guards refuse; `AGENTS.md` "Tasks" gets the core rules and a
  pointer; `docs/agents/triage-labels.md` as in decision 11.
- **README**: a short section: what the tracker checks do, the install command, the Codex `/hooks` step.
- **Order and Git**: decision 4; the branch is `andreas-t67`; the source submodule is not touched.

## Testing Decisions

- The copy's own test suite runs inside `tools/tracker/` and passes (it needs nothing outside the folder).
- The checker of the copy runs in full mode on this repository and reports no error; its pre-commit mode is tried on a
  staged task list with a stale edge in a temporary clone (refused).
- The install command (offered mode) is tried on a temporary clone with a worktree: files written, git-ignored, the
  worktree commit runs the check, no committed file changed.
- No new tests are written here: the tooling's tests live with the tooling.

## Out of Scope

- Installing the hooks for anyone (decision 1); Andreas runs the install himself afterwards.
- The offered install mode and the guard change in Andreas's own tooling (decisions 6, 7; built there first).
- Changes to the source submodule.
- Syncing the copy automatically.

## Further Notes

- Until decisions 6 and 7 are built in Andreas's tooling, this branch is not merged.

## Tickets

### T-83: Tracker copy and task-list migration

**What to build:** `tools/tracker/` is a copy of Andreas's tracker folder at a pushed commit, with `SOURCE.md`, and
`tracker.toml` sits at the top level (decisions 1, 8–10, Implementation Decisions). The task list and the four specs
are migrated: status markers per decision 9, `Status: ticketed` lines per decision 8, long entries moved per decision 3.

**Blocked by:** None in `TASKS.md`; waits for the offered install mode and the guard change in Andreas's own tooling to
be merged and pushed there (decisions 6, 7), since the copy is taken at that commit.

- [x] The copy's test suite passes inside `tools/tracker/`; no file of the copy is edited here.
- [x] The copy's checker reports no error on this repository.
- [x] Every ticket of decision 9 carries its marker; trackers and plain tasks carry none; `[side-tool]` stays.
- [x] No `TASKS.md` line is over 300 characters; nothing of the moved text is lost.
- [x] Offered install tried on a temporary clone with a worktree: files git-ignored, worktree commit checked.

### T-84: Rules text and README entry

**What to build:** the claim, close and parent rules, the status markers and gate, overrides by deciders, and what the
checker and guards refuse are written in `docs/agents/issue-tracker.md`; `AGENTS.md` "Tasks" carries the core rules and
a pointer; `docs/agents/triage-labels.md` explains `ready-for-agent` as replaced by the status markers; `README.md` has a
short section on the install command and the Codex `/hooks` step (decisions 2, 5, 11).

**Blocked by:** None (can start immediately).

- [x] A reader learns from `docs/agents/issue-tracker.md` alone how to claim, close and mark tickets here.
- [x] `AGENTS.md` names the core rules and points there.
- [x] `README.md` tells a person how to switch the hooks on for their clone.
- [x] No text names anything outside this repository except "Andreas's own tooling". (except tools/tracker/SOURCE.md, which records the origin by design, decision 20 in User Stories)
