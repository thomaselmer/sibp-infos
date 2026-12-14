# Code review: T-91 (merged into `andreas-t86-slice1`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
(fast-forward). Source: since `05ec9f7` up to `d45f611` (reviewed); fixes `55e0f7e`, `d88c1fe`, `d7c19cc`;
integration branch at `d7c19cc`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-91, with the grilling record `docs/T-86_Grilling.md`.

## Standards

No AI material, ticket or ADR IDs in the source or its commit messages.

| # | Finding | Outcome |
|---|---|---|
| S1 | Menu radii 10px and 6px outside the 4/8/12 scale | Fixed `d7c19cc` (duplicate `.menu*` CSS removed) |
| S2 | Raw px paddings and min-width in the menu | Kept: same as `.select-list` |
| S3 | Reset menu re-implements the T-89 select menu, without keyboard and focus handling | Fixed `d88c1fe`, `d7c19cc` (shared `MenuButton`) |
| S4 | `ResetMenu` as a sub-component of the page | Fixed with S3 |
| S5 | Job type compared in the view to pick "Dateien"/"Seiten" | Fixed `55e0f7e`, `d7c19cc` (`unit` in the status API) |
| S6 | Name `all`; `--fill` type hack; `!important` against the inline width | Fixed `d7c19cc` |
| S7 | Merged-dict-then-override and cryptic key list in `_status` | Fixed `55e0f7e` |
| S8 | `BUILDING_JOBS` next to the stages | No finding |
| S9 | `bordered_page_count` out of order in `__all__` | Fixed `55e0f7e` |
| S10 | Three count queries per poll could be one aggregate | Pool (suggested) |
| S11 | Start button only with new work | See P3 |
| S12 | Re-renders | No finding |
| S13 | Step state only in `data-state`; progressbar range missing | Fixed `d7c19cc` (hidden state text, range; reduced motion already global) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | "After a reset that stage and every later one show waiting" untested | Fixed `55e0f7e`, `d7c19cc` (tests, passed without code change); an `embed_page` reset leaves "Dokumente bilden" as it is, because embedding does not feed the borders: open for Andreas |
| P2 | A stage with failures shows the green check | Open for Andreas |
| P3 | "Verarbeitung starten" only when new work exists; the "Neue Unterlagen bereit" callout has no button now | Open for Andreas |
| P4 | `BUILDING_JOBS` also used for existing grouping counts | Kept: same values |
| P5 | Stage 4 `done` could exceed `total` (pages beyond the page limit) | Fixed `55e0f7e` (count within the page limit) |

## Side findings (for the sorting at the end)

| # | Finding | Suggested outcome |
|---|---|---|
| X1 | `ruff check .` in `backend/` reports 58 errors outside `app` and `tests` (mostly migrations) | pool |
| X2 | `test_tokens_of_a_result_too_late_count_as_wasted` and the grouping retry test failed once each, passed on rerun | joins T-72 |
