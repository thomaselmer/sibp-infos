# Code review: T-92 (merged into `andreas-t86-slice1`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
`5f7e42b` (conflict only in the imports of `verarbeitung/page.tsx`). Source: `d7c19cc..5f7e42b` (reviewed); fixes
`8fd39aa`, `a4b8972`, `7578e85`, `9b5b264`, `dac184a`, `2027c48`, `da1a84b`, `1b92c8e`, `df45b65`; integration branch
at `df45b65`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-92, with the grilling record `docs/T-86_Grilling.md`.

## Standards

No AI material, ticket or ADR IDs, secrets or real data in the source or its commit messages.

| # | Finding | Outcome |
|---|---|---|
| S1 | `.badge` raw 11px size | Fixed `8fd39aa` (`--t-11`) |
| S2 | `GET /documents` queries | No finding (one query, no N+1) |
| S3 | Opening one row re-rendered every row | Fixed `df45b65` (memoised rows, stable toggle; test) |
| S4 | Loading, error, empty states | No finding |
| S5 | Narrow layout lost table semantics and column headers; no `aria-controls` | Fixed `df45b65` (roles, `data-label`, `aria-controls`; narrow CSS not seen in a browser) |
| S6 | Zustand labels duplicated `stateLabels` | Fixed `a4b8972` |
| S7 | Pages body (error/skeleton/empty) written twice | Fixed `7578e85` (`PagesBody`) |
| S8 | `source_files`/`source_file`/`source_pages` as a clump and positional pair; optional TS types | Fixed `9b5b264` (`source` object, required types) |
| S9 | `BorderState` built field by field in the row | Fixed `dac184a` (`borderStateOf`) |
| S10 | `source()`/`.doc-source` for both file origin and reasons | Fixed `2027c48` (`origin()`, `.doc-origin`, `.doc-reasons`) |
| S11 | `classification` a plain string | Fixed `9b5b264` (`Literal`) |
| S12 | Doc toggle repeats the explorer toggle | Fixed `da1a84b` (shared class); one chevron once the upload tree has moved (T-90) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | No waiting/changes at batch level in the list; a closed "Ohne Dokument" with only over-tier pages shows none | Open for Andreas |
| P2 | A closed Beilage that has Beilagen shows two badges | Open for Andreas |
| P3 | "Ohne Dokument" reasons in the Quelle column | No finding |
| P4 | Card layout of the table below 860 px, not asked for | Kept: needed on the phone, cheap |
| P5 | New backend fields | No finding (needed for Quelle, badge, reasons) |
| P6 | Titles "Dokument n"/"Anlage n": an open Beilage reads "Beilage Anlage 1" | Open for Andreas |
| P7 | Zustand pill only for "In Bearbeitung"/"Fehler" | Kept: as in the prototype |
| P8 | Band counts Beilagen as Dokumente and "Ohne Dokument" pages as Seiten; band Seiten ≠ sum of rows | Open for Andreas |
| P9 | Parent row counted its Beilagen's waiting pages also while open | Fixed `1b92c8e` (only while closed) |
| P10 | Plural "n Beilagen" not confirmed | Open in the spec (unchanged) |

## Side findings (for the sorting at the end)

| # | Finding | Suggested outcome |
|---|---|---|
| X1 | Frontend ESLint config in the old `.eslintrc` format, not read by the installed ESLint (joins T-89 X3) | pool |
