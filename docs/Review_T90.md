# Code review: T-90 (merged into `andreas-t86-slice1`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
`261450c` (conflicts in `lib/api.ts` and `verarbeitung/page.tsx` against the T-92 review fixes). Source:
`df45b65..261450c` (reviewed); fixes `4811261`, `0a3a029`, `5c9b32d`, `cd68b02`, `b102dee`, `9132518`; integration
branch at `9132518`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-90, with the grilling record `docs/T-86_Grilling.md`; also T-89 review P3.

## Standards

No AI material, ticket or ADR IDs or secrets in the source or its commit messages.

| # | Finding | Outcome |
|---|---|---|
| S1 | `/page-tree` read all files and pages on every 2 s poll during an upload | Fixed `4811261` (no pages or jobs of files not started; test) |
| S2 | Reload rule in three mechanisms; slow answers could pile up | Fixed `0a3a029` (one rule, no reload while one is waiting; test) |
| S3 | Whole open tree re-rendered on each toggle or refresh | Fixed `cd68b02` (memoised rows, stable toggle) |
| S4 | A failed background refresh replaced the tree with the error | Fixed `5c9b32d` |
| S5 | Tree of plain `div`s, regression from the table; `Dot` label without role | Fixed `cd68b02` (`treegrid`, `aria-level`, `role="img"`) |
| S6 | "Not started" decided in several places | Fixed `4811261`, `cd68b02` |
| S7 | `project, path, depth, nodes` passed through every level | Fixed `cd68b02` (`TreeContext`) |
| S8 | `verarbeitung/page.tsx` still calls `api.files` | Kept: needed for the file names in "Neue Unterlagen bereit" |
| S9 | Page passes the open-nodes state into the tree | Drop: needed for "+ n" and "anzeigen" |
| S10 | Long unwrapped readme line; "Upload n" naming | Fixed `b102dee` (no "Upload n" left) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | "Noch nicht gestartet" stayed closed, so the growth during the upload was invisible | Fixed `cd68b02` (opens when an upload starts; newest batch and its folder open at first sight, as in the prototype) |
| P2 | Group rows without the prototype's counts | Fixed `4811261`, `cd68b02` ("n Dateien · n Seiten", folders "n Dateien") |
| P3 | Table footer "Summe · n Dateien" and "n Dateien verarbeiten →" removed | Open for Andreas |
| P4 | Interpretations (single-page files as rows, not-started files do not open, "anzeigen" opens on the upload page, 2 s throttle) | No finding |
| P5 | `pages_pending` in the reload key | Kept: the tree shows dots |

## Side findings (for the sorting at the end)

| # | Finding | Suggested outcome |
|---|---|---|
| X1 | Join refusal "Das erste Dokument eines Uploads hat kein voriges Dokument." says "Upload" for "Stapel" | pool (or with T-94, which touches the refusals) |
| X2 | `useLoad` drops stale answers but does not abort the requests | pool |
| X3 | Folders under "Noch nicht gestartet" show no state dot (always ok there) | Kept, noted |
