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
