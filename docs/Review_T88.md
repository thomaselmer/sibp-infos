# Code review: T-88 (merged into `andreas`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on branch `andreas-t88` before the merge; the merge
was a fast-forward, so the reviewed code is the merged code.
Source: since `550b1a7` up to `142bff8` (reviewed); fixes `61cf30c`, `dd323c0`, `21dbc57`; merged at `21dbc57`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-88 with the general implementation and testing decisions.

## Standards

No hard violations: no AI material, ticket or ADR IDs in the source or its commit messages; all colours in the
token blocks.

| # | Finding | Outcome |
|---|---|---|
| 1 | Message timings as code constants, not in `config/<env>.yaml` | Kept: fixed design values (Andreas, "6 ok") |
| 2 | "Erneut versuchen" kept the error on screen until the answer, no loading shown | Fixed `61cf30c` (test added) |
| 3 | The failed-apply wording written twice | Fixed `61cf30c` (`applyFailed`) |
| 4 | Project context value rebuilt on every render | Fixed `61cf30c` (memoised) |
| 5 | Action bar read a ref while rendering | Fixed `61cf30c` (`canShow` registered) |
| 6 | Timers cleared inside a state update | Fixed `61cf30c` |
| 7 | Skeleton label on a plain `div`; status messages named "Meldung" over their text | Fixed `61cf30c` |
| 8 | Radii outside the 4/8/12 scale | Fixed `61cf30c` (the sidebar's own radii stay as built) |
| 9 | The load-with-retry pattern repeated four times | Fixed `dd323c0` (`useLoad`; Andreas, "7 shared hook") |
| 10 | `Message.action` not used yet | Kept: the spec asks for messages with a button; first used by T-94 |
| 11 | `failed` formatter parameter with one caller | Fixed `61cf30c` (plain message) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| 1 | On a phone the sidebar hides the project box and the connection line | Kept as built (Andreas, "3 ok") |
| 2 | Empty "Dokumente" named no next step | Fixed `61cf30c` |
| 3 | Reduced motion removed the fades too | Fixed `61cf30c` (fades and colour changes stay) |
| 4 | Plain messages paused on hover too; close button not asked for | Pause fixed `61cf30c`; close button kept |
| 5 | Gold ring on a changed dot is also a T-93 checkbox | T-93 ticks it (Andreas, "2 ok") |
| 6 | Navy and gold changed in dark mode | Brand navy and "§" gold in both modes, `21dbc57` (Andreas, "4 dark mode yes"); light mode as is |
| 7 | Dot tests check a class and drawn symbols | Kept (Andreas, "5 yes") |
| 8 | Messages with a button (6 s, hover pause) untested | Open until T-94 produces one (Andreas, "1 ok") |

Not run: the e2e suite (needs the full local stack).
