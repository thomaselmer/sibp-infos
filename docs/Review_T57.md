# Code review: T-57 (merged into `andreas-t56-57`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
`a37dc1c` (fast-forward from `df45b65`). Source: `df45b65..a37dc1c` (reviewed); fix `0e85a89`; integration branch
at `0e85a89`.
Spec: `docs/Grouping_and_Classification.md`, ticket T-57, within "Spec: slice Dokumente bilden (T-21)".

The behaviour was already in place (`clear_documents` keeps corrections, `applied_border` and `border_pending`;
`correction.page_id` cascades on delete; the confirmation says "Ihre Korrekturen bleiben erhalten"). T-57 adds the
tests the ticket asks for; no production code changed.

## Standards

No AI material, ticket or ADR IDs, secrets or real data in the source or its commit messages.

| # | Finding | Outcome |
|---|---|---|
| S1 | `idle_events` and `run_again.finished()` repeat the file's `idle()` check | Fixed `0e85a89` (one `idle(..., has_job=...)`) |
| S2 | `reset_through_the_api` set `app.state.stage_reset` and `registry` without restoring them | Fixed `0e85a89` (`monkeypatch.setattr`); unused `resettable = {}` dropped |
| S3 | Duplicate confirmation test in `page.test.tsx` | Fixed `0e85a89` (folded into the reset-menu test) |
| S4 | `(sessions, database_url, redis_client, tmp_path, ...)` passed through every helper | Not fixed: file-wide pattern older than T-57 |
| S5 | Names `after`/`shown`, tuple comparisons of `(applied_border, border_pending)` | Judgement call, kept |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | "user's borders winning" not shown: the app's border agreed with the user's | Fixed `0e85a89` (app decides `new_document`, the user's `continuation` wins, app value kept beside it) |
| P2 | Only `ocr_page` and `decide_border` resets tested | Fixed `0e85a89` (adds `embed_page`; `assemble_document` is not offered by the reset API) |
| P3 | "removed only with its page" tested by a direct page delete (no API deletes pages yet) | Kept: proves the cascade; the reset test covers survival |
| P4 | T-56 absent from the range | No finding: separate ticket on the same branch |

## Open for a decider

1. The confirmation says "Ihre Korrekturen bleiben erhalten" without naming the user's borders; the ticket asks that
   it "says the user's corrections stay". Kept as built unless Andreas wants the borders named.

## Tests

`scripts/test.sh` full backend suite: 465 passed, 1 skipped, 1 failed — the known flaky
`test_one_retry_recovers_grouping_with_a_distant_ingest_failure[assemble_document]` (T-72), which passed on reruns
and on the untouched tip. Frontend `npm test` 98 passed, `npm run typecheck` clean.

## Acceptance fixes (2026-12-15)

**Run choice from "Änderungen anwenden".** With waiting changes and other open work, "Änderungen anwenden" did not
ask what the run should do, unlike "Verarbeitung starten". It now opens the same run choice (source merge `848ee0b`,
on dev). Reviewed on both axes; findings fixed before the merge.

**No way to continue after a reset.** Andreas on dev: "the reset cleared it however theres no restart button appearing
now, but theres work which could be done, this is a bug". After a reset of "Dokumente bilden" the pages were read but
had no border decision and no document; the status counted them as no kind of work, so the page said "Verarbeitung
abgeschlossen" without "Verarbeitung starten". Fix on source `andreas` (merge `1f9b03f`): `688da75` (such pages count as
open pages, so "Offene Seiten bereit" offers the run; the user's borders win in the rebuilt documents), review fixes
`7327394`.

Review of `688da75` (both axes, one pass): two broken rules, one spec conflict and three count gaps, all fixed in
`7327394`, which had no second review:

- The count had a rule of its own beside the run's planning and drifted from it (e.g. a batch with a failed reading
  in the middle offered nothing). Now one function, `planned_grouping`, serves the run and the status.
- "Only failures" also grouped pages never grouped. It now leaves them open
  (`docs/Retry_and_Run_Choice.md`, "Implementation Decisions").

Known gap, not fixed: in a project moved to a smaller tier, a run may group pages beyond the limit that were read
earlier without offering them as open pages first.

Checks on `1f9b03f` (`scripts/checks.sh`, 2026-12-16): lint clean, 244 unit, 300 integration (1 skipped), typecheck
clean, 219 frontend. Pushed to dev on 2026-12-16 ("merge and push that i can have a look at it", Andreas).
