# Code review: T-56 (merged into `andreas-t56-57`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), twice: after the merge `fa16fa2` (source
`0e85a89..fa16fa2`), and as the closing review of T-56 and T-57 together (`13c5278..a292bec`, where `13c5278` is
the reviewed tip of `andreas-t86-slice1` brought in by the merge `4037a93` for T-94's change-and-join). Fixes
`5f03caf`, `4037b72`, `a292bec`, `78644c3`, `1bc08c8`, `4ab82fb`; reviewed tip `4ab82fb`.
Spec: `docs/Grouping_and_Classification.md`, ticket T-56, within "Spec: slice Dokumente bilden (T-21)", amended by
the review grilling `docs/T-56_Review_Grilling.md` (Q1–Q4, R2.1) and "Andreas's scenarios".

## First review (after `fa16fa2`)

### Standards

| # | Finding | Outcome |
|---|---|---|
| S1 | Changed pages read once without and once with a lock (race) | Fixed `5f03caf` (one locked read) |
| S2 | Window rule restated in `pages_reaching` and `resolve_window` | Fixed `5f03caf` (`FOLLOWING_PAGES`) |
| S3 | "Classification once applied" rule restated | Fixed `5f03caf` (one helper) |
| S4 | Inline border PUTs beside the `split` helper | Fixed `5f03caf` |
| S5 | `__all__` order; misplaced comment in `api.ts` | Fixed `5f03caf` |
| S6 | `applyChanges` tolerated an empty body | Fixed `5f03caf` |

### Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | Spec said both "lapses" and "is removed" for a border on a page that became `discard` | Decided Q1 "keep"; spec amended with grilling record |
| P2 | A kept join overrode a border a later change made fixed (process and keep pages mixed) | Decided Q2; fixed `4037b72` |
| P3 | A join after pages that became `discard` at a batch start was never assembled | Decided Q3; fixed `4037b72` |
| P4 | Notice called a join a "Grenze"; computed at request time | Decided Q4; fixed `4037b72` |
| P5 | No combined test of a reset followed by apply | Fixed `5f03caf` |

From the draft scenarios Andreas found that a lapsing split lets the app join two documents again; decided R2.1
"move with a notic": the split moves to the next page (`4037b72`), marked where it acts (`a292bec`).

## Closing review (`13c5278..a292bec`)

### Standards

| # | Finding | Outcome |
|---|---|---|
| C1 | The carry rule of a moved split written five times, already differing | Fixed `78644c3` (`_carried_split_source`, bounded to the nearest earlier bordered page); `_lapse` keeps a Python check for the post-apply classifications |
| C2 | Clearing a moved split: the relaxed 409 accepted any page without a document | Fixed `78644c3` (only a null border on a page holding a border correction) |
| C3 | Extra documents fetch after apply (needless request, delayed the run) | Fixed `1bc08c8` |
| C4 | Notice's change-and-join copied T-94's without busy state or refresh | Fixed `1bc08c8` (`useChangeAndJoin`) |
| C5 | Correlated EXISTS per row without bound | Fixed `78644c3` |
| C6 | Names, tuples, reason strings, `PageRef` clump, stale comments | Fixed `78644c3`, `1bc08c8` (`LapseReason` StrEnum, named rows, nested page reference) |
| C7 | Event of a cleared moved split | No finding: the event names the effect on the documents (T-55); a change in `78644c3` from a wrong instruction was undone in `4ab82fb` |

### Spec

| # | Finding | Outcome |
|---|---|---|
| Q1 | Scenario 2's action never showed: the documents were not rebuilt when the notice was built | Fixed `78644c3`, `1bc08c8` (the apply answer carries the join change; T-94's change-and-join also from a page, one core; end-to-end API test) |
| Q2 | Success text said both changes wait; only the classification does | Fixed `1bc08c8` |
| Q3 | No reset test with a moved split | Fixed `78644c3` |
| Q4 | Stale spec lines (testing line, T-56 checkbox) | Fixed in this repository `d0cf65c` |
| Q5 | "Moved" notice where the split changes nothing | Fixed `78644c3` |

## Decided

- Request-time notice and action label may rarely differ from the applied result; the click acts on the current
  state: "ok" (Andreas, 2026-12-14).

## Open for a decider

- A lapsed join keeps its "Ihre Zusammenführung" mark in the "Dokumente" view, where the join button stays hidden;
  the change-and-join is offered only in the apply notice.

## Tests

Full backend suite at `4ab82fb`: 505 passed, 1 skipped. Frontend at `1bc08c8`: `npm test` 147 passed,
`npm run typecheck` clean (`4ab82fb` touches the backend only). Earlier runs saw the known flaky
`test_one_retry_recovers_grouping_with_a_distant_ingest_failure[assemble_document]` (T-72) and once
`test_pool.py::test_delayed_job_waits_and_keeps_priority`, each passing on rerun.

## Acceptance fix (2026-12-14)

Andreas on dev: "i set a border before removed it and put it back and it was in the without doc folder, but the
sequence should still hold"; after a reload the page (a photo) stayed in "Ohne Dokument" ("Noch keinem Dokument
zugeordnet"). Cause: border jobs load their inputs when queued and an assembly's stretch is fixed when queued, so
jobs of an earlier apply still waiting in the pool ran on old classifications; an old border result set the discard
border on a page back in use, and an old assembly built a stretch the borders no longer make, leaving later pages
unassembled. Fix on source `andreas-t56-accept`: `a94162c` (a stale border result is decided again; a stale stretch
is not assembled), review fixes `0ebd858` (the check also covers tier results), `c0de2bc` (one stretch rule through
`_stretches_around`; window size from `FOLLOWING_PAGES`). Review (both axes, one pass): one bug (tier results skipped
the check, fixed), duplicated stretch rule and hard-coded window size (fixed), `resolve_window` kept (building on
`window_bounds` would add a pass per window). States already stuck on dev need a reset of "Dokumente bilden" or a
new apply around the page.
