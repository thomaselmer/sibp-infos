# Export a project as a reference dataset (T-65)

Spec for T-65 `[ready-for-agent]`, a ticket of T-61 (`docs/Corrections_as_Data.md`). It fixes the representation
that `docs/Reference_Dataset.md` left to this task. Decisions: grilled with Andreas on 2026-12-07 (below). Terms:
`GLOSSARY.md` (suggestion, correction, reference dataset, side tool). Builds on T-62 (correction rows), T-63 (the
suggestion's model) and T-64 (the two switches).

## Problem Statement

Andreas wants to measure processing against a project's known state without restoring a database dump: today the
side tools read pages from a dev `pg_dump` in a throwaway Docker database and must know the database tables. The
application has no way to hand out one project's pages with their suggestions, their models and the user's
corrections. Such an export must not leak personal data, and it must not happen in an environment or for a project
where tuning with corrections is not allowed.

## Solution

An admin command writes one project as a CSV file in the reference dataset format, extended by the fields the
application knows: per page its identity, its file and the file's page count, the suggestion with its model, the
correction if any, and the document the application suggested. It refuses unless the environment allows tuning with
corrections and the project agrees. It never writes user names. The side tools (T-66) read this file instead of a
dump.

## User Stories

1. As Andreas, I want to export one project with one command, so that I can compare a run without a database dump.
2. As Andreas, I want to name the project by its name or its id, as with the tier and tuning commands, so that I
   need not look up ids.
3. As Andreas, I want to be told when no project or several projects have the name I gave, so that I export the
   right one.
4. As Andreas, I want the export written to a file I name, so that it lands outside Git where real data belongs.
5. As Andreas, I want the command to refuse to overwrite an existing file, so that an earlier export is not lost by
   accident.
6. As Andreas, I want the command to refuse with a clear message when the environment does not allow tuning with
   corrections, so that no environment exports corrections by accident.
7. As Andreas, I want the command to refuse with a clear message when the project does not agree, so that only
   projects whose owners agreed are exported.
8. As Andreas, I want one row per page in Akt order, so that the file reads like the project.
9. As Andreas, I want each row to carry the file's content hash and the page index, so that the golden converter can
   match pages to golden files.
10. As Andreas, I want each row to carry the application's page identity, so that a rerun of the same project matches
    page by page.
11. As Andreas, I want each row to carry the file's identity and its page count, so that the converter can find
    duplicate files and incomplete documents as it does from a dump today.
12. As Andreas, I want each row to carry the suggestion and the model that made it, so that compare measures the
    suggestion and shows which model was measured.
13. As Andreas, I want each row to carry the user's correction if there is one, so that corrections can be put on
    top of the golden reference.
14. As Andreas, I want `classification` to hold the correction where there is one and the suggestion otherwise, so
    that the export of a fully reviewed project can serve as a reference on its own.
15. As Andreas, I want the format document to state that an uncorrected page's `classification` is an unchecked
    suggestion, so that nobody takes an unreviewed export for known values.
16. As Andreas, I want each row to carry the document the application suggested for the page, so that compare can
    measure grouping from the export.
17. As Andreas, I want `document_key` left empty until border corrections exist, so that a suggested document is
    never mistaken for a known one.
18. As Andreas, I want pages of files without a content hash left out and their number reported, so that every row
    can be matched and nothing is silently missing.
19. As Andreas, I want the command to say how many pages it wrote, so that I see at once whether the export is
    complete.
20. As Andreas, I want no user names, upload names or paths in the export, so that no personal data leaves the
    application with it.
21. As Andreas, I want the source's readme to describe the command, so that I find it again later.

## Implementation Decisions

- **Command:** a new admin tool beside the tier and tuning tools, run as a Python module with a project (name or id)
  and a required output path. It chooses the project with the shared project chooser of those tools. Exit code 0 on
  success, 1 with a message on standard error for a refusal or an unknown project.
- **Order of checks:** the environment switch (`tuning_with_corrections`) first, then the project, then its agreement
  (`agrees_to_tuning`), then the output file. Nothing is written when any check fails; the file is created
  exclusively, so an existing file is never overwritten.
- **Reading:** through the modules' public interfaces only (ADR-paragraph-82b-0004): the projects module for the
  project and its agreement, the settings for the switch, and one new public read function of the Akt module that
  returns per page of a project, in Akt order, the fields below in a single query (page, its file, its correction
  joined; no query per page).
- **Columns, in this order:** `file_hash, page_index, classification, document_key, page_id, suggestion,
  suggestion_model, correction, suggested_document, file_id, file_page_count`.
  - `file_hash`: the file's SHA-256 content hash; `page_index`: the page's zero-based index in its file.
  - `classification`: the correction where there is one, otherwise the suggestion; empty when neither exists (a page
    not read yet).
  - `document_key`: empty until border corrections exist (T-55); then the key of the known document. As built with
    T-55 (amended 2026-12-08): the id of the document the page is in, as the effective borders form it (the user's
    applied border where there is one, else the app's); empty for a page in no document.
  - `page_id`, `file_id`, `suggested_document`: the application's ids; `suggested_document` empty for a page in no
    document (e.g. a discard page). Since T-55 (amended 2026-12-08), `suggested_document` is the document as the
    app's borders alone form it, whatever the user changed: the id of its first page.
  - `suggestion`, `suggestion_model`: the page's current suggestion and the model that made it; empty if not read.
  - `correction`: the user's choice, empty if none.
  - `file_page_count`: the page count of the file.
- **Encoding:** UTF-8 CSV with a header row and `\n` line ends, as the converter writes the reference format.
- **Left out:** pages of files without a content hash; the command reports their number. No user names, file names,
  paths, texts or features.
- **Limit of `classification`:** stated in `docs/Reference_Dataset.md`: for an uncorrected page it is the unchecked
  suggestion, so the export alone is a reference only for a project whose pages were all reviewed. For the golden
  project the reference stays the converter's output with the corrections on top (I-2 round 3).
- **Documents:** `docs/Reference_Dataset.md` gets the export's fields and the limit; the source's readme describes the
  command; the T-65 ticket in `docs/Corrections_as_Data.md` points here.

## Testing Decisions

- Good tests check behaviour at the seam (command in, file and messages out), not internal steps or table layouts.
- **One seam, the export command:** integration tests against a test database, in the style of the tier and tuning
  tool tests. A made-up project gets files, pages, suggestions with a model, corrections and a document through the
  application's public functions; the test calls the command and checks only the CSV and its messages: columns and
  values in Akt order, correction else suggestion in `classification`, `document_key` empty and `suggested_document`
  filled, no user names, pages of files without a content hash left out and counted, refusals when the environment
  switch is off, when the project's agreement is off, for an unknown project and when the output file exists.
- The new Akt read function is tested only through the command.
- Prior art: the integration tests of the tier and tuning tools; isolated test database and Redis (own
  `DATABASE_NAME` and `P82B_TEST_REDIS_DB`).
- Made-up data only.

## Out of Scope

- Compare and the converter reading the export, and removing the dump reader: T-66.
- Known documents from border corrections: T-55 fills `document_key`.
- A per-page "reviewed" mark that makes an uncorrected suggestion a known value (Andreas: "a now b later"): own task.
- An export customers start themselves, or a screen for it.
- Using real users' corrections for tuning in prod.
- Pushing; a push of `andreas` in the submodule deploys to dev and is Andreas's step.

## Further Notes

Decisions (Andreas, 2026-12-07, T-65 grilling):
- Q1/Q5: `classification` = correction, otherwise suggestion ("1 id like a but it assumes a review after every run
  for everything ..."; "5 a now b later": state the limit now, a reviewed mark later).
- Q2: `document_key` for known documents, empty until T-55; `suggested_document` for the application's document
  ("2 yes"). This replaces "document key empty until documents exist" in the T-61 ticket, written before T-52/T-53
  built documents.
- Q3: `file_id` and `file_page_count` added for the converter ("3 yes").
- Q4: command shape, no overwrite, Akt order, files without content hash left out and counted ("4 yes").
- Seam: one, the export command ("yes").
