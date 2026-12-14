# Code review: T-86 slice 1 as a whole (T-89 to T-95 on `andreas-t86-slice1`)

Date: 2026-12-14. Whole-picture review after all seven tickets were merged and reviewed one by one
(`docs/Review_T89.md` … `docs/Review_T95.md`). Two axes, run separately (skill `code-review`). Source:
`c9af9a9..13c5278` (reviewed); fixes `a3e764b`, `f241ad0`, `d62a775`, `0166d6f`, `59d9694`, `db83c33`, `42e7af7`,
`9aa6307`, `f165760`, `604cddd`, `52a189a`, `87f5294`, `d9861e5`; integration branch at `d9861e5`.
Tests at `d9861e5`: backend 475 passed, 1 skipped; frontend 143 passed, type check clean.
Spec: `docs/T-86_Redesign_Spec.md` (slice 1). The spec has no "Andreas's scenarios" section; user stories 1–46 were
walked instead (stories 47–70 need slice 2).

## Standards

| # | Finding | Outcome |
|---|---|---|
| FS1 | Merge subjects name branches `andreas-t9x` | Drop: same practice as the pushed history (`andreas-t70`, `andreas-t54`) |
| FS2 | Readme out of date (split, join, reset, stepper, switch, stop); stale docstring | Fixed `d9861e5` |
| FS3 | `TreeNode` type kept old explorer kinds and fields | Fixed `a3e764b` |
| FS4 | `PageTile` `state` prop without caller | Fixed `f241ad0` |
| FS5 | CSS rules without users | Fixed `f241ad0` |
| FS6 | Two chevrons | Fixed `f241ad0` (`Chevron`) |
| FS7 | Two state dots | Fixed `f241ad0` (`StateDot`) |
| FS8 | "explorer" class names | Fixed `f241ad0` (`.node-toggle`, `.state-dot`) |
| FS9 | "Stapel n" tag three times | Fixed `f241ad0` (`BatchTag`) |
| FS10 | Kind names written as literals | Fixed `d62a775` (`kindName()`); state label wording open |
| FS11 | Pages without a document loaded in two places | Fixed `0166d6f` |
| FS12 | Document count computed twice | Fixed `59d9694` (`documentCount`) |
| FS13 | Classification menu hand-built beside `MenuButton` | Fixed `db83c33` |
| FS14 | Documents reloaded on every status change | Fixed `42e7af7` (`lib/statusKeys.ts`) |
| FS15 | `"ihre-uploads"` in three places | Fixed `9aa6307` |
| FX1 | Menus still slid in under reduced motion | Fixed `87f5294` (found while fixing) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| FP1 | Story 29: stage 1 reads "x von y Dateien", spec "x von y Seiten" | Open for Andreas |
| FP2 | Story 39: visible label "Vor Seite N trennen", spec "Hier trennen" | Fixed `f165760` (visible "Hier trennen", page number in the accessible name) |
| FP3 | Classification names "Relevant, nicht ausgewertet"/"Irrelevant" beside "Beilage" | Fixed `604cddd` (Aktenseite, Beilage, Verwerfen; also the "Ohne Dokument" reason "Irrelevant" → "Verwerfen": open for Andreas) |
| FP4 | Story 20: refused list under the result line, not in "Ihre Uploads" | Open for Andreas (see T-89 P4) |
| FP5 | A waiting border counts on the upload page where border marks are not shown | Open for Andreas |
| FP6 | With the switch off, the batch-start refusal says there is no document before, though one is shown | Open for Andreas (wording) |
| FP7 | The user mark stands for the user's border and for the "von Ihnen geändert" count | Open for Andreas |
| FP8 | Spec checkboxes without tests (reload, PDF fade, old labels gone, ring, unread refusal in the frontend) | Fixed `52a189a` |

## Side findings (for the sorting)

| # | Finding | Suggested outcome |
|---|---|---|
| FX2 | Documents load twice at the start of the processing page (before and with the live status) | Kept: the list still loads if the status stream fails |
| FX3 | Stepper test and one upload-tree test time out now and then in full parallel runs | joins T-72 |

## Sorting (Andreas 2026-12-14: "ok, continue" on the suggested outcomes)

All open findings of `Review_T89.md` … `Review_T95.md` and of this review, numbered 1–23 in the chat list, sorted as
suggested:
- **Fix now (5):** 4 stage with failed pages shows the green check (T-91 P2); 8 "Beilage Anlage 1" (T-92 P6);
  13 classification menu marks the app's suggestion again (T-93 P6); 18 waiting borders counted on the upload page
  (FP5); 19 batch-start refusal with "Nach Stapel" off (FP6). Built on source branch `andreas-t86-sort`.
- **Keep (as built):** 1 drop zone does not open the picker (T-89 P4); 2 quota hint in the card (T-89 P7); 3 refused
  list under the result line (FP4); 5 start button only with new work (T-91 P3); 6 `embed_page` reset leaves
  "Dokumente bilden" (T-91 P1); 7 stage 1 "x von y Dateien" (FP1); 9 band counts (T-92 P8); 10 two badges, no
  batch-level marks (T-92 P1, P2); 12 table footer removed (T-90 P3); 16 T-94 join rules (pending classification,
  "Verwerfen" kept, repeat 200); 17 reason "Irrelevant" → "Verwerfen" (FP3).
- **Confirmed wording:** 11 plural "n Beilagen"; 14 "Ihre Zusammenführung", "Trennung: Vorschlag (keine Trennung)" /
  "(Trennung)"; 15 refusal texts for unread or failed pages.
- **Pool (`docs/Findings_Pool.md`):** 20 user mark with two meanings (`[ui-question]`); 21 two labels for a failed
  reading; 22 side findings (`useLoad` abort, first upload request abort, frontend lint, `ruff` outside `app`,
  first-view opening with the switch off, `File` references kept, three count queries, arrived-array copy).
- **T-72:** 23 tests that failed once in full runs, added to `docs/Flaky_Grouping_Retry_Test.md`.

## Fix-now items after the sorting

Built on `andreas-t86-sort`, fast-forwarded into `andreas-t86-slice1` at `871485a`: 4 → `7a3fd46` (stage "fertig, mit
Fehlern"); 8 → `44be62e`; 13 → `6767d5e` ("Aktenseite · Vorschlag" until the user chooses); 19 → `5043647` ("Das erste
Dokument eines Stapels gehört nicht zum Stapel davor."); 18 → `9559d3e`, `dbb6ddb` (upload page counts only
classification changes: `classifications_pending`, `changed` without user borders). Follow-up review (both axes):
the half-done `changed` count of 18, two missing tests, two helpers and a readme sentence, fixed `dbb6ddb`, `871485a`;
the `borders` flag kept as built. Tests at `871485a`: backend 476 passed, 1 skipped; frontend 149 passed.
