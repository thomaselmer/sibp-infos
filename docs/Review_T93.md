# Code review: T-93 (merged into `andreas-t86-slice1`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
`159d727` (conflict in `verarbeitung/page.test.tsx`: old upload-tree tests dropped, they live in
`unterlagen/uploads.test.tsx`). Source: `9132518..159d727` (reviewed); fixes `f229a3c`, `1f09fd9`; integration branch
at `1f09fd9`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-93, with the grilling record `docs/T-86_Grilling.md`.

## Standards

Tokens, shared hooks and components, no ticket/ADR IDs or AI material: as settled.

| # | Finding | Outcome |
|---|---|---|
| S1 | Split gap, join link and chip below 44 px on touch | Fixed `1f09fd9` (hit area on coarse pointers; not tried on a device) |
| S2 | Join not reachable on a closed row | Kept: the spec shows join only while the document is open |
| S3 | `useBorder` ran in every row, open or closed | Fixed `f229a3c` (mounted only with its control) |
| S4 | Touch flag left set after a scrolled touch; armed state kept on a keyboard split | Fixed `f229a3c` (tests) |
| S5 | Every gap named "Hier trennen"; menu placement in the gap | Fixed `f229a3c` ("Vor Seite N trennen"); menu covers part of the next card, not clipped: kept |
| S6 | Loading and error cues of split/join | No finding |
| S7 | `.waiting-mark` rule repeated four times | Fixed `1f09fd9` |
| S8 | Gold line defined twice, magic 28px | Fixed `1f09fd9` (`--gap-foot`) |
| S9 | Names of suggestion labels; docstring out of date | Fixed `f229a3c` |
| S10 | Page `BorderState` built inline | Fixed `f229a3c` (`borderStateOfPage`) |
| S11 | `UserBorder` as a thin shared wrapper | Kept |
| S12 | `.select-list-start` far from its siblings | Fixed `1f09fd9` |
| S13 | Mixed prop shapes of the controls | Fixed with S3 (`{project, page, state, onSaved}`) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | Clock on a split gap only for a pending border | No finding |
| P2 | Chip shows a clock and the waiting count (implementer said no clock) | Kept: the code and tests show both; the report was wrong |
| P3 | Scrolled touch then keyboard arms instead of splitting | Fixed `f229a3c` (see S4) |
| P4 | Tap elsewhere cancels the armed gap | Kept: harmless |
| P5 | "Vorschlag der App: …" in titles and labels | Kept: carried over |
| P6 | Classification menu no longer marks the app's suggestion while the user has not chosen | Open for Andreas |
| P7 | Wording "Ihre Zusammenführung"; "Trennung: Vorschlag (keine Trennung)" / "(Trennung)" | Open for Andreas |
| P8–P10 | Join in the open row; chip on a closed row; no strip in the upload tree | No finding |
| P11 | A wrapped strip row starts with a gap | Kept: it is the only split target before that card; an overlay layout would change the spacing |
