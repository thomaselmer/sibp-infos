# ADR-paragraph-82b-0010: Tracker checks and guards are vendored into this repository

- **Status:** Accepted
- **Date:** 2026-12-07
- **Decided by:** Andreas (2026-12-07)

## Context
Tasks of this project live in `TASKS.md` with blocking edges (`Blocked by: T-<n>`). Nothing checks those edges:
T-52 kept `Blocked by: T-47` after T-47 was done and moved to `TASKS_Done.md`, and its parent T-21 repeated the
stale condition in its `Next:` line. Andreas's own tooling (outside this repository) already has a task checker, a
pre-commit hook, a status gate for tickets and guards on spawning implementers and merging, which fit his way of
working. This repository is standalone (ADR-paragraph-82b-0001): people without access to Andreas's tooling must be
able to work here with the same rules. Discussed with Andreas on 2026-12-07 (T-67).

## Decision
- This repository carries its own copy of the tracker checks and guards in `tools/`, with a `SOURCE.md` naming
  origin and version. Nothing here depends on a path or file outside this repository.
- It takes over everything: the task checker (IDs, Done limit, line length, blocking edges), the pre-commit hook,
  the status gate (`[status: ...]` markers instead of `[ready-for-agent]`, a status line in each spec), and the
  spawn and merge guards (Andreas, 2026-12-07).
- The rules for claiming and closing tickets and for parents and children are written in full in `AGENTS.md` and
  `docs/agents/issue-tracker.md`.
- The copy is never synced automatically. When Andreas works here, his sessions compare the copy and the rules
  with his own tooling and ask him about each difference: bring it here, take it back, or keep it on purpose
  (recorded in `SOURCE.md`).

## Alternatives considered
- Reference Andreas's tooling from here: no duplication, but breaks the standalone rule for everyone else.
- A separate package installed by both: one source and no drift, but more setup and release work for a few
  hundred lines of code.
- Rules only, no checks: nothing to maintain, but stale edges like T-52's are not caught.

## Consequences
- Two copies can drift; the compare on Andreas's side makes each difference an explicit decision.
- Existing tickets T-52 to T-66 and their specs need status markers and spec status lines, and long `TASKS.md` lines
  need shortening, before the guards are switched on; otherwise the guards refuse work in progress (T-67).
- TBD — ask: whether the guards are installed for every person working here, or only offered.
