# Corrections as data (T-61)

Status: ticketed — grilled (docs/Corrections_as_Data.md, Andreas 2026-12-08)

Spec for T-61 `[ready-for-agent]`. Decisions: I-2 (rounds 1 to 3 of 2026-12-07), ADR-paragraph-82b-0009 (Accepted).
Terms: `GLOSSARY.md` (suggestion, correction, reference dataset, side tool). Builds on T-60 (`docs/Golden_Cleanup.md`):
the reference dataset format and compare exist there.

## Problem Statement

Users correct what processing suggests, so far a page's classification. Today a correction is a value on the page
that a reset of reading clears together with the suggestion, and the application does not record which model made
the suggestion. So the user's work is lost on a reset, against the concept ("human corrections are never
overwritten", D02), and nothing of it can serve later as a known correct result. Andreas wants to tune processing
against corrected results: first his golden project, later possibly real users' projects, which needs their
agreement and Thomas's (and legal) answer first. To compare a run with corrections on his machine, compare currently
has to restore a database dump and know the database tables.

## Solution

A correction becomes data of its own: one current row per corrected object and kind, holding the suggestion it
replaced, the user's choice, the model that made the suggestion, who and when. It survives a reset of reading and a
rerun; only removing its object removes it. Processing keeps writing its suggestion beside it, so the suggestion can
be measured. An admin command exports one project as a reference dataset; it works only where the environment allows
tuning with corrections and the project agrees, both off by default and off in prod. Compare in the side tools reads
that export instead of a database dump.

## User Stories

1. As a user, I want my corrected classification of a page kept when the project is read again, so that my work is
   never lost (D02).
2. As a user, I want the application to show my choice where I corrected a page, also after a new reading, so that
   what I see stays what I decided.
3. As a user, I want a correction I applied to stay applied after a new reading, so that I do not have to apply it
   again.
4. As a user, I want a correction I made but did not apply yet to keep its waiting mark after a new reading, so that
   "Änderungen anwenden" still offers it.
5. As a user, I want to undo a correction (back to the suggestion), so that a wrong correction does not stay.
6. As a user, I want a later correction of the same page to replace the earlier one, so that only my current choice
   counts.
7. As a user, I want a page's correction removed when the page or its file is removed, so that no correction points
   at nothing.
8. As a user, I want the notice before a reset to tell me that my corrections stay, so that I know what a reset
   does.
9. As Andreas, I want each correction to keep the suggestion it replaced and the model that made it, so that I can
   tell "the user disagreed with an old model" from "the user disagrees with the current one".
10. As Andreas, I want each correction to keep who made it and when, so that corrections can be traced inside the
    application.
11. As Andreas, I want processing to keep writing its new suggestion beside a correction, so that quality is measured
    on the suggestion and not on the corrected value.
12. As Andreas, I want each suggestion stored with the name of the model that made it, so that a reference dataset
    shows which model was measured.
13. As Andreas, I want the corrections made before this change carried over, with the model unknown, so that no
    existing correction is lost by the migration.
14. As Andreas, I want an admin command that exports one project as a reference dataset, so that I can compare a run
    on my machine without a database dump.
15. As Andreas, I want the export to give per page the application's page identity, the file's content hash and the
    page index, the suggestion with its model, and the correction if any, so that compare has everything it needs.
16. As Andreas, I want the export to leave out user names, so that no personal data leaves the application with it.
17. As Andreas, I want the export's document key left empty until documents exist, so that the format already has
    the field grouping needs later.
18. As Andreas, I want the export to refuse unless the environment allows tuning with corrections, so that no
    environment exports corrections by accident.
19. As Andreas, I want the export to refuse unless the project agrees, so that only projects whose owners agreed are
    exported.
20. As Andreas, I want both switches off by default, so that nothing is exported until someone decides it.
21. As Andreas, I want prod to refuse to start with the environment switch on, so that real users' corrections are
    not used before Thomas and legal advice have answered.
22. As Andreas, I want to set a project's agreement with an admin command, as with the tier, so that no screen is
    needed before the workflow is decided.
23. As Andreas, I want the admin command to list projects with their agreement, so that I can see which ones can be
    exported.
24. As Andreas, I want compare in the side tools to read the export, so that it no longer needs Docker, a dump or
    knowledge of the database tables.
25. As Andreas, I want to rerun my golden project after a change and compare again, with my corrections kept, so
    that the tuning loop works without uploading again.
26. As Andreas, I want the data model and architecture documents updated, so that they no longer say a rerun deletes
    what people entered.

## Implementation Decisions

- **Correction table:** a new table, one row per corrected object and kind (unique on project, kind and object). Kind
  now: page classification; borders and order follow with T-55 and T-56. Columns: project, kind, object, the
  suggestion it replaced, the user's choice, the model of that suggestion (nullable: unknown for carried-over
  corrections), the user, the time. It belongs to the processing content of a project, so it hangs on the project
  and falls under Row Level Security like other content (ADR-paragraph-82b-0008). A later correction of the same
  object replaces the row; undoing a correction deletes the row. No history table.
- **Page:** the page's own user classification column goes; the correction row takes its place. The applied
  classification and the waiting mark stay on the page and keep their meaning for "Änderungen anwenden". The page
  gets the model name of its suggestion, written by `ocr_page` from the model the answer reports.
- **Correcting:** the module that owns pages keeps its public function for correcting a classification; it now
  writes or deletes the correction row, copies the current suggestion and its model into it, and sets the waiting
  mark as today. The API's page responses keep giving the user's classification, now read from the correction.
- **Reset of reading:** clears only the suggestion (text, classification, its model, features) and turned images as
  today; correction rows, the applied classification and waiting marks stay. A reading after the reset writes a new
  suggestion beside them. The notice before a reset says that corrections stay.
- **Removal:** a correction is removed with its object (database cascade from the page; for later kinds from their
  object).
- **Migration:** existing user classifications become correction rows with the page's current classification as the
  suggestion and the model unknown; then the page column is dropped.
- **Switches:** an environment setting in `config/<env>.yaml` that allows tuning with corrections, off by default;
  the prod guard refuses to start with it on (like recordings and the fake model). A flag on the project for its
  agreement, off by default, set and listed with an admin command beside the tier tool.
- **Export:** an admin command that writes one project as a reference dataset in the format of T-60, filling the
  fields the export adds: page identity, suggestion, its model, correction (choice) if any; plus file content hash,
  page index; document key empty until documents exist. No user names. It refuses with a clear message when the
  environment switch or the project flag is off. It reads through the modules' public interfaces
  (ADR-paragraph-82b-0004).
- **Compare (side tool):** reads the export; the temporary dump reader of T-60 is removed. The reference format
  document is updated where the export fills fields.
- **Documents:** `docs/Data_Model.md` and `.html` (correction table, page columns, rerun note reversed), the
  architecture sections that describe resets, the source's readme for the two admin commands and the setting.
- The learning of weights from corrections stays out ("ok for now keep the learning out").

## Testing Decisions

- Good tests check behaviour at the seam (requests and commands in, responses and files out), not internal steps or
  table layouts.
- **Seam 1, API:** correct a classification, apply, reset reading, read again: the correction, the applied state and
  the waiting marks are kept, a new suggestion stands beside them; a later correction replaces the earlier one;
  undoing returns to the suggestion; removing a file removes its corrections; the reset notice says corrections stay.
  Prior art: the integration tests of correcting, applying and resetting (T-49 to T-51).
- **Seam 2, export command:** a made-up project with pages, suggestions and corrections gives the expected reference
  dataset; no user names in it; refuses with either switch off. Prior art: the integration test of the tier tool.
- **Seam 3, settings:** the environment switch defaults to off; prod refuses it on. Prior art: the prod guard tests in
  the settings tests.
- **Seam 4, compare:** made-up export files in the side tools' tests; a correction never changes the measure. Prior
  art: T-60's compare tests.
- The migration is checked on a copy of a local database with corrections made by hand.
- Made-up data only; real data stays local.

## Out of Scope

- Using real users' corrections for tuning in prod: waits for Thomas and legal advice (a questionnaire follows).
- Learning weights from corrections.
- A screen for a project's agreement, and an export customers start themselves.
- Corrections of borders and order (T-55, T-56) beyond the kind field that allows them.
- Prompt versions; only the model name is kept.
- Matching similar but different images (T-25).
- Pushing; a push of `andreas` in the submodule deploys to dev and is Andreas's step.

## Further Notes

- Thomas confirms against D02 before prod that corrections survive resets and reruns, together with the correction
  workflow of T-46.
- Work in worktrees of their own, on branches from `andreas`; no AI material or reference to this repository in the
  submodule's files or commits.
- The ADR stays Proposed until Andreas accepts it.

## Tickets

Entries T-62 to T-66 in `TASKS.md`; work them blockers first, each in a fresh session with `/implement`.

### T-62: Corrections survive a reset (tracer)

**What to build:** a user's correction of a page's classification is kept as a correction of its own and survives a
reset of reading; the application keeps showing the user's choice, and a new reading writes its suggestion beside it.

**Blocked by:** T-60

**Status:** ready-for-agent

- [ ] A correction is one row per project, kind and object: the suggestion it replaced, the user's choice, who and
  when; a later correction replaces it, undoing deletes it
- [ ] Existing user classifications are carried over by the migration (suggestion from the page, model unknown), and
  the page's own column for them goes
- [ ] The API's page responses still give the user's classification; correcting and "Änderungen anwenden" work as
  before
- [ ] A reset of reading keeps corrections, the applied classification and waiting marks; a new reading writes a new
  suggestion beside them
- [ ] The notice before a reset says that corrections stay
- [ ] Removing a file or page removes its corrections
- [ ] The correction falls under the project's Row Level Security
- [ ] `docs/Data_Model.md` and `.html` updated, the rerun note reversed; resets in `docs/Architecture.md` updated

### T-63: Suggestions carry their model

**What to build:** every suggestion of a page's classification is stored with the name of the model that made it, so
a correction records which model the user disagreed with.

**Blocked by:** T-62

**Status:** ready-for-agent

- [ ] `ocr_page` stores the model name its answer reports with the page's suggestion
- [ ] A reset of reading clears it with the suggestion
- [ ] A new correction copies the suggestion's model; a correction carried over keeps "unknown"
- [ ] Replayed and fake answers store the model name they report
- [ ] The data model document shows the new field

### T-64: Switches for tuning with corrections

**What to build:** an environment can allow tuning with corrections, and a project can agree to it; both are off by
default, and prod refuses to start with the environment switch on.

**Blocked by:** T-60

**Status:** ready-for-agent

- [ ] A setting in `config/<env>.yaml`, off by default; prod refuses to start with it on (as for recordings and the
  fake model)
- [ ] A flag on the project for its agreement, off by default
- [ ] An admin command beside the tier tool sets and clears the flag and lists projects with it
- [ ] The source's readme describes the setting and the command
- [ ] The data model document shows the flag

### T-65: Export a project as a reference dataset

**What to build:** Andreas exports one project's state as a reference dataset with an admin command, where both
switches allow it.

Spec: `docs/Reference_Export.md` (grilled 2026-12-07); it replaces "document key empty until documents exist"
below with `document_key` empty until T-55 and a `suggested_document` column.

**Blocked by:** T-63, T-64, T-60

**Status:** ready

- [ ] Writes the reference dataset format of T-60: per page the application's page identity, the file's content
  hash, the page index, the suggestion with its model, the correction (choice) if any; document key empty until
  documents exist
- [ ] Contains no user names
- [ ] Refuses with a clear message when the environment switch or the project's flag is off
- [ ] Reads through the modules' public interfaces
- [ ] The source's readme describes the command

### T-66 `[side-tool]`: Compare reads the export

**What to build:** compare in the side tools measures a run from the export, so it no longer needs a database dump,
Docker or knowledge of the database tables.

**Blocked by:** T-65

**Status:** ready

- [ ] Compare reads export files; the temporary dump reader of T-60 is removed
- [ ] A correction in the export never changes the measure; the suggestion is measured
- [ ] The reference dataset format document describes the fields the export fills
- [ ] `docs/Golden_Tests.md` describes the loop with the export
