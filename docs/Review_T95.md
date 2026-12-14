# Code review: T-95 (merged into `andreas-t86-slice1`)

Date: 2026-12-14. Two axes, run separately (skill `code-review`), on the integration branch after the merge
`942f987` (no conflicts). Source: `1f09fd9..942f987` (reviewed); fixes `847bf44`, `63bb7bb`, `b827375`, `5d3e715`,
`3d31966`, `15da8a0`, `bd7cde7`, `25f55e7`, `dd32e20`; integration branch at `dd32e20`.
Spec: `docs/T-86_Redesign_Spec.md`, ticket T-95, with the grilling record `docs/T-86_Grilling.md`.

## Standards

No ticket/ADR IDs or AI material in the source or its commit messages.

| # | Finding | Outcome |
|---|---|---|
| S1 | Switch 32 px high; raw radius and shadow | Fixed `847bf44` (44 px, `--r-pill`, `--shadow-knob`) |
| S2 | `localStorage` unguarded (private mode, blocked storage) | Fixed `63bb7bb` (fallback in memory; test) |
| S3 | One failed batch request hid all pages of "Ohne Dokument" across batches | Fixed `b827375` (error and retry per batch; test) |
| S4 | Merged folders rebuilt per poll | Kept: O(n log n) per poll, not per render |
| S5–S7 | Memoised rows, tab sync, switch semantics | No finding |
| S8 | Table wrapper repeated | Fixed `3d31966` (`DocumentTable`) |
| S9 | `batch={0}` dummy with `across` | Fixed `3d31966` (`scope` union) |
| S10 | State severity order written twice | Fixed `5d3e715`, `3d31966` (`worst()`) |
| S11 | `batch` meaning "tag to show"; unclear names | Fixed `15da8a0`, `3d31966` (`batchTag`, `batchTree`) |
| S12 | "All batches" key logic in three places | Fixed `3d31966` (`withoutDocumentKey`) |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | Off list in Akt order? | Fixed `bd7cde7` (endpoint already lowest batch first; frontend fixture corrected, tests) |
| P2 | Beilage folding and split/join with the switch off untested | Fixed `bd7cde7`, `25f55e7` (tests) |
| P3 | Merged folders kept only the first folder's fields | Fixed `5d3e715` (all fields combined, stable key) |
| P4 | "Dokument n" numbered through all batches | Kept (spec silent); for Andreas to see |
| P5 | De-duplicated reasons, worst state in the all-batches row | Kept |
| P6 | `batch` on file nodes of `/page-tree` | No finding |
| P7 | Batch shown per group above the pages of "Ohne Dokument", not on each page | Kept: same information |
| P8 | Possible flip after hydration with the setting off | No finding (test `dd32e20`: data loads after the value is settled) |
| P9 | Collator also folded accents | Fixed `5d3e715` |
| P10 | "All batches" key added with the switch on | Fixed `3d31966` |
| P11 | Folder names differing only in case stay two folders | Kept (as in the backend; spec silent) |

## Side findings (for the sorting at the end)

| # | Finding | Suggested outcome |
|---|---|---|
| X1 | Off view on the upload page: nothing opens by itself at first sight (no batch node) | pool |
| X2 | `test_start_run_retries_pages_whose_reading_failed` failed once in a full run, passed alone | joins T-72 |
