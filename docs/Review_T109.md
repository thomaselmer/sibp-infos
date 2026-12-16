# Code review: T-109, the run choice dialog on both pages

Date: 2026-12-15. Two axes, run separately (skill `code-review`). Source: `0f0a81d..5130eff` (reviewed); fixes
`31a5146` on `andreas-t109`, checked against the findings by reading its diff. Tests at `31a5146`: frontend 246 passed,
type check clean; no backend change. Spec: `docs/Remove_Files.md`, ticket T-109 and "Applying". All four criteria met.

## Standards

| # | Finding | Outcome |
|---|---|---|
| S1 | No success message on the upload page after a choice that starts a run | Fixed: "Die Verarbeitung wurde gestartet — …" |
| S2 | Readme silent on the dialog counting all changes, the button only classifications | Fixed |
| S3 | Unused `changes` in `verarbeitung/page.tsx` | Fixed |
| S4 | Comment described `changed` as `applied` | Fixed |
| S5 | `capture()` and scenarios copied between the page tests | Fixed (`frontend/test/runChoice.tsx`, run for both pages) |
| S6 | "Has new work" derived in page and hook | Fixed |
| S7 | Dialog exported without a user, unused defaults | Fixed |
| S8 | `RunChoicePage` held options | Fixed (`RunChoiceOptions`) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | Same as S1 | Fixed |
| P2 | While an upload runs, the dialog offers the files already there; the rest form a later batch. Same rule as on the processing page, but uploads run here | Decided (Andreas, 2026-12-15): "ok, but give the option to queue it once finished"; "direct start make it show a warning with 2 choices start directly or like wait for upload and queue it"; built as a follow-up |
| P3 | Failed steps, new work alone, moved split, lapsed join with its button and reload untested on the upload page | Fixed |
| P4 | Bar button not waiting during the change-and-join of the dialog's notice | Fixed, both pages |
| P5 | Upload page's button counts classifications only, the dialog all changes | Decided (Andreas, 2026-12-15): "yes", count all changes in both; built as a follow-up |

## Follow-up: Andreas's decisions on P2 and P5

Planned start after the upload, warning on "Verarbeitung starten" during an upload, one count of changes. Source
`31a5146..aa9dff4`, reviewed on both axes; fixes `9f8c0ab`, `b5459b4`; merged with T-108 in `0cc9f00`, then `497f0f2`.
Both tickets together were reviewed once more over `0f0a81d..497f0f2`; fixes `3901c0e`, `0c8038a`, verified by a fresh
reviewer, then `90ef8d1`. `scripts/checks.sh` green at `0c8038a` (unit 244, integration 315 passed and 1 skipped,
frontend 297); at `90ef8d1`, a frontend change only, frontend 298 passed and type check clean. Not tried in a browser.

| # | Finding | Outcome |
|---|---|---|
| F1 | Plan started while a second upload ran, after leaving the page and returning | Fixed: one upload per tab, kept in the shell |
| F2 | New files nobody ticked were run when the upload ended with the dialog open | Fixed |
| F3 | Lost transfers counted as files the server refused, so the plan started | Fixed: with any lost transfer nothing starts |
| F4 | Plan fired after "Abbrechen" (other requests pending; last files being confirmed; preparing) | Fixed |
| F5 | New files took open pages along and the other way round | Fixed: `new_files` and `open_pages` in `POST /runs` |
| F6 | Later choice appeared ticked, or only after the first file had arrived | Fixed |
| F7 | Later choice became "now" after a lost or cancelled upload | Fixed: unticked |
| F8 | Row of an arrived upload opened at every visit, then stayed closed on return | Fixed: closed only when the user closed it |
| F9 | Names, duplicated code, plan mixed with the upload | Fixed |
| F10 | Uploads of other tabs or users do not count for the warning | Decided (Andreas, 2026-12-15): "1 yes": warn for them too, "Nach dem Upload starten" only for the own upload; built, see below |
| F11 | During an upload "Änderungen anwenden", "Fehlgeschlagene erneut versuchen" and open pages alone open the dialog first | Follows from offering the later choice during the whole upload; Andreas sees it on dev |
| F12 | After the development reset of "Dokumente bilden", borders never tried are planned by a run with failed steps though open pages are left out, and the status does not count them as open | Fixed with the merge of the T-57 restart fix (2026-12-16), see below |
| F13 | `test_document_borders.py::test_a_pdf_starts_and_ends_documents_and_is_split_by_the_rules` failed once in a full run, then passed 3 times alone and in two full runs | Cause unknown, error text not kept; watch |

## Uploads of other tabs and users (F10)

Source `90ef8d1..16028e4`, documents `a62fec1` (Architecture v51), reviewed on both axes; fixes `c5c5f74` and `873a91f`.
`scripts/checks.sh` green at `c5c5f74`. Not tried in a browser.

| # | Finding | Outcome |
|---|---|---|
| G1 | Two booleans for three states, a value passed through, constant rebuilt, type against comment, stale comment | Fixed |
| G2 | A file of another's running upload dropped here too makes that upload count as this tab's own: no warning until it ends | Kept as a known limit, in the readme and `Architecture.md` |
| G3 | Own upload shown as another's for up to 30 s when the answer of its request was lost or the tab reloaded before it | Kept as a known limit, documented |
| G4 | Own and other uploads together: only the own warning shows, and a planned start can split the other upload | Kept as built; Andreas told |
| G5 | `Architecture.md` gave old times for the sign of life | Fixed (10 s and 30 s, from the config files) |
| G6 | `uploads_open` counts files, `uploads_sending` lists uploads | Kept: the older name is used in several places |

## Merge of `andreas` and a look in the browser (2026-12-16)

Source `andreas` at `1f9b03f` (T-57 restart fix, T-72, T-118) merged into `andreas-t105-slice1`: `db1e25d`; then `0d98064`.

- **Conflict in `pipeline/runs.py`.** The T-57 fix counts read pages never grouped as open pages. The run passes
  `open_pages` (not `new_work`) to the planning, so a run without open pages leaves them, also when it retries failed
  steps (F12). Test: `test_a_run_without_open_pages_leaves_borders_never_tried_open`, red with `new_work`.
- **Seen in a browser** on the local e2e stack, made-up data, 1280 and 390 px: upload under way, warning (own upload,
  another's), planned start on both pages, start by itself, two uploads not started, dialog during an own and another's
  upload, a batch of several uploads.

| # | Finding | Outcome |
|---|---|---|
| H1 | On a phone the warning was wider than the screen: text and main button cut off | Fixed `0d98064`, end-to-end test in `app.spec.ts` |
| H2 | An upload's second line starts with "·" where the name and the rest do not fit on one line | Wording is the spec's; Andreas told |

`scripts/checks.sh` green at `0d98064` (244 unit, 322 integration with 1 skipped, 312 frontend), end-to-end 68 of 68.
The merge resolution and `0d98064` had no separate review.
