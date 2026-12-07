# Golden cleanup: side tools out of the source (T-60)

Spec for T-60 `[side-tool]` `[ready-for-agent]`. Decisions: I-2 (rounds 1 to 3 of 2026-12-07), ADR-paragraph-82b-0009
(Proposed). Terms: `GLOSSARY.md` (suggestion, correction, reference dataset, side tool, golden dataset).

## Problem Statement

Andreas wants to tune processing against known correct results: process the golden dataset in the dev application,
compare what processing suggests with what is known to be right, change the processing, and compare again. The
golden work of T-34 instead grew into the application's source: a share reader of about 900 lines, label files with
proposals and approval by renaming, order proposals, findings, snapshots, a golden browser test, its own
configuration and Docker stack and a manual workflow. None of it is needed by a user of the application, it makes
the source larger and harder to read, and it builds a second way of correcting results beside the corrections in the
application. The compare command that Andreas actually uses (T-45) lies on a side branch inside the source as well.

## Solution

Everything that only serves checking or tuning becomes a side tool in a folder of its own in this repository, outside
the source submodule, and imports nothing from the application. Two side tools remain:

- the **golden converter**, which turns the golden dataset's folder structure and `types.csv` into a reference
  dataset;
- **compare**, which measures the application's suggestions against a reference dataset and shows the change from
  an earlier comparison.

The source keeps only what users or the application's own tests need. Recording and replaying model answers stays in
the product as test infrastructure, with a folder setting of its own. All golden-only code, configuration, stack,
workflow and tests leave the source, and the documents describe the new way of working.

## User Stories

1. As Andreas, I want to process the golden project in the dev application like any other project, so that I tune
   against the real application and not a separate stack.
2. As Andreas, I want the golden converter to turn the golden folders and `types.csv` into a reference dataset, so
   that the known truth exists in one format without writing labels by hand.
3. As Andreas, I want the converter to find which uploaded file belongs to which golden file by its content, so that
   file names given at upload do not matter.
4. As Andreas, I want files the converter cannot place (unmatched, ambiguous, outside type folders, in folders
   missing from `types.csv`) listed and counted but not measured, so that only known data is measured.
5. As Andreas, I want compare to show per class how many pages processing classified right, so that I see where
   classification is weak.
6. As Andreas, I want compare to show per golden document whether processing grouped it exactly, split it or joined
   it with another, so that I see grouping quality once documents exist.
7. As Andreas, I want compare to show the change from an earlier comparison, so that I see whether a change to the
   processing helped.
8. As Andreas, I want compare to measure the suggestion and never the corrected value, so that my own corrections do
   not make the numbers look perfect.
9. As Andreas, I want compare to read the application's pages from a dev database dump until the export of T-61
   exists, so that I can keep tuning in between.
10. As Andreas, I want the only code that knows the database tables to be that one temporary dump reader, so that
    T-61 can replace it with the export without touching the rest.
11. As Andreas, I want the side tools to run on my machine with the golden share mounted, so that real data never
    goes into Git or an external service.
12. As Andreas, I want the side tools to have their own Python project and tests, so that they do not depend on the
    application's code or dependencies.
13. As Andreas, I want the reference dataset format described in one document of this repository, so that the
    converter, compare and later the application's export (T-61) agree on it.
14. As a developer, I want the source submodule free of golden-only code, configuration, Docker stack, workflow and
    tests, so that the source holds only what users or the application's tests need.
15. As a developer, I want recording and replaying model answers kept, with a folder setting of its own, so that tests
    without real model calls still work and the setting no longer depends on the golden dataset.
16. As a developer, I want record mode to write only into the folder its setting names, without knowledge of the
    golden share's `ds_` folders, so that the product knows nothing about the share's layout.
17. As a developer, I want the golden-only setting for the order similarity threshold removed, so that no unused
    setting remains.
18. As a developer, I want the unit, integration and end-to-end suites (with the fake model) green after the removal,
    so that nothing the product needs was removed by mistake.
19. As a developer, I want a search of the source for golden references to come back empty, apart from the general
    recordings and the admin tool for tiers, so that the cleanup is complete.
20. As a developer, I want the source's readme to describe recordings and tiers without the golden stack, so that it
    matches the source.
21. As Andreas, I want `docs/Golden_Tests.md` to describe the loop (process, correct, reference dataset, compare,
    change, compare again) and the side tools, so that the document matches what exists.
22. As Andreas, I want `docs/Architecture.md` section 11 and the testing line in `AGENTS.md` to say that the golden
    dataset is checked by side tools outside the source, so that agents do not build golden code into the source
    again.
23. As Andreas, I want the marker `[side-tool]` listed with the triage markers for tasks, so that a task shows
    before it starts where its code goes.
24. As Andreas, I want the empty error catalogue removed while the rule "every error found becomes a test first"
    stays, so that no unused document remains.
25. As Andreas, I want to upload the golden project in the application by hand on dev, as in T-33, so that no browser
    test is needed for it.
26. As Andreas, I want the recordings already on the share kept and still usable, so that the 574 OCR and 493
    embedding answers of T-33 are not lost.

## Implementation Decisions

- **Side tools folder:** a top-level folder in this repository (not in the submodule) with its own Python project,
  dependencies and tests. It imports nothing from the application. It finds the share through the variable
  `P82B_GOLDEN_DATASET_DIR` in the local environment.
- **Reference dataset format:** one file per project, one row per page, described in a new document in `docs/`.
  Fields now: file content hash, page index within the file, classification, document key (which pages form one
  document). Fields the export of T-61 adds: the application's page identity, the suggestion, the correction if any,
  the model or version. The converter fills only the fields it knows. The encoding (CSV with a header row is
  suggested, as `types.csv`) is fixed in that document.
- **Golden converter:** takes over from the share reader the type mapping from `types.csv`, the file filtering (only
  type folders, `ds_` folders excluded) and the matching of golden files to uploaded files by exact content hash
  (ambiguous and unmatched files reported). Matching similar but different images waits for the duplicate checks
  (T-25).
- **Compare:** a pure core that takes a reference dataset and the application's pages and returns the measures:
  classification right per class, grouping per golden document as exact, split or joined (as sets of pages; page
  order not judged), and the gaps that are counted but not measured; plus the change against an earlier comparison.
  A document that is both split and joined counts in both measures (Andreas, 2026-11-26).
  It measures the suggestion; when the input carries a correction, the correction is ignored for the measure.
- **Application pages until T-61:** a temporary reader restores a dev `pg_dump` into a throwaway local PostgreSQL
  container (as the T-45 command does) and returns pages with file hash, page index, classification and document.
  It is the only side-tool code that knows the database tables; T-61 replaces it with the export.
- **Removed from the source:** the share reader with labels, proposals and approval, order proposals and checks,
  findings, reports and its commands; the snapshot command; the golden tier helper used only by golden tests; all
  golden unit, integration and input-file tests; the golden browser test with its Playwright configuration; the
  golden end-to-end configuration; the golden Docker Compose file; the golden workflow and run script; the golden
  scripts in the frontend package and the golden switch in the end-to-end stack script; the golden order similarity
  setting; `P82B_GOLDEN_DATASET_DIR` and `P82B_INPUT_DATASET_DIR` where only golden code used them. The compare
  command on the branch `andreas-modes-readme` is not merged into the source; it moves to the side tools.
- **Kept in the source:** live, record and replay of model answers with the fake model, the prod guard, token
  counting that skips recorded answers, and the admin tool that sets a project's tier.
- **Recordings folder:** a setting of its own in `config/<env>.yaml` instead of a path under the golden dataset;
  local and dev point to the recordings already on the share, so they stay usable. Record mode writes only into that
  folder; the check for a `ds_` folder goes, and with it the AI module's reading of `P82B_INPUT_DATASET_DIR` and
  `P82B_GOLDEN_DATASET_DIR` (its only use of them in application code).
- **Documents:** `docs/Golden_Tests.md` rewritten for the loop and the side tools (its T-34 tickets section goes);
  `docs/Architecture.md` section 11 and its history file; the testing line in `AGENTS.md`;
  `docs/agents/triage-labels.md` gets `[side-tool]`; `docs/Error_Catalogue.md` removed; the source's readme.
- **Tasks:** T-34 and T-45 close into T-60; T-37 to T-42 are already closed.

## Testing Decisions

- Good tests check behaviour at the seam (what goes in, what comes out), not internal steps.
- **Seam 1, golden converter:** made-up golden folder trees with a made-up `types.csv` in temporary folders; check the
  reference dataset, the reported gaps and the hash matching (identical content, renamed file, ambiguous file,
  missing file). Prior art: the layout and measures tests of the share reader in the source.
- **Seam 2, compare:** made-up reference datasets and made-up application pages; check classification per class,
  exact, split and joined documents, gaps, the change against an earlier comparison, and that a correction does not
  change the measure. Prior art: the compare tests of T-45 on `andreas-modes-readme`.
- The dump reader is checked by hand against a real dev dump (Docker needed); it is temporary.
- **Product side:** no new seam. The existing unit, integration and end-to-end suites (fake model) stay green; the
  settings tests cover the recordings folder setting and the prod guard.
- **Completeness:** a search of the source submodule for golden, `ds_` folders and the removed settings returns only
  the kept recordings and tier code.
- No test uses real data; real-data runs stay local.

## Out of Scope

- Corrections as data, the two switches for tuning with user corrections, and the export (T-61).
- Page order comparison (with T-55 and T-56) and key info measures.
- Matching similar but different images (T-25).
- Learning from corrections ("ok for now keep the learning out").
- An automatic check in CI that keeps golden code out of the source (`/retro` after T-60).
- Pushing; a push of `andreas` in the submodule deploys to dev and is Andreas's step.

## Further Notes

- Work in worktrees of their own, for this repository and the submodule, on branches from `andreas`.
- No AI material and no reference to this repository's tasks, ADRs or paths in the submodule's files or commits.
- The share is real data: the side tools read it locally only; no excerpts of it in files, tests or commits.
