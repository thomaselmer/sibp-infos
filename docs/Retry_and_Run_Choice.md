# Retry failed jobs and choose what a run does (T-71)

Spec for T-71 `[ready-for-agent]`. Decisions: grilling with Andreas on 2026-12-07 and 2026-12-08 (Q1 to Q20, entry
T-71 in `TASKS.md`). Comes from T-43 item 4. Terms: `GLOSSARY.md` (run, job, attempt, waiting change, apply changes,
page limit).

## Problem Statement

After a run in which jobs failed (e.g. 11 pages whose reading failed), the processing page says "Verarbeitung mit
Fehlern abgeschlossen" but offers no way to try them again. "Verarbeitung starten" appears only while new files or
files whose splitting failed are ready, and the only retry button, "Dokumentbildung erneut versuchen", appears only
when document building failed. A user whose pages failed to be read is stuck.

When the user does press "Verarbeitung starten", it does everything at once: it processes the new files, retries
every failed job, and applies every waiting change. The user cannot retry failures without handing over the changes
they are still working on, or process new files without the retries.

## Solution

The processing page knows three kinds of work:

- **New work**: files never processed, and pages that were never tried (e.g. pages within the page limit after a
  tier upgrade, pages read before search preparation existed, or read pages whose documents were removed by a reset
  of "Dokumente bilden"). They are additional data, not failures.
- **Failed jobs**: jobs whose latest attempt failed, in any stage including splitting files and building documents.
- **Waiting changes**: corrections not yet applied.

The box "Neue Unterlagen bereit" (or "Offene Seiten bereit") keeps "Verarbeitung starten" and appears only with new
work. The box "Verarbeitung mit Fehlern abgeschlossen" gets "Fehlgeschlagene erneut versuchen"; the separate box
"Dokumentbildung erneut versuchen" goes away, its message becomes a line in the failure box. When both new work and
failures exist, the new-work box shows and says that failed steps can be retried too.

When two or more kinds of work exist, either button opens one dialog with a checkbox per kind that exists, all ticked;
"Ausführen" (disabled while none is ticked) and "Abbrechen". With one kind only, the button acts at once. The run then
does exactly what was chosen, and while it runs the progress box names the choice.

## User Stories

1. As a user, I want a button "Fehlgeschlagene erneut versuchen" after a run with failed jobs, so that I can get my
   failed pages processed without help.
2. As a user, I want that button in the box "Verarbeitung mit Fehlern abgeschlossen", so that I find it where the
   failure is reported.
3. As a user, I want one retry button for all failures, including document building, so that I do not have to tell
   kinds of failure apart.
4. As a user, I want the message about documents that could not be built kept as a line in the failure box, so that I
   still know what failed.
5. As a user, I want the stage bars to keep showing "N fehlgeschlagen", so that I see how much failed without a count
   on the button.
6. As a user, I want a failure counted only when the latest attempt failed, so that a retried success no longer shows
   as failed.
7. As a user, I want "Verarbeitung starten" only while new work exists, so that the button means "process my new
   uploads".
8. As a user, I want files whose splitting failed listed as failures, not as new uploads, so that each box shows one
   kind of work.
9. As a user, I want pages that become processable after a tier upgrade treated like new uploads, so that they are
   not shown as errors.
10. As a user, I want pages that never got search preparation treated like new uploads, so that old data is completed
    without looking like a failure.
11. As a user, I want the new-work box titled "Neue Unterlagen bereit" with new files and "Offene Seiten bereit" with
    open pages only, so that the title says what is there.
12. As a user, I want the label "2 neue Dateien verarbeiten", "Offene Seiten verarbeiten" or "2 neue Dateien und
    offene Seiten verarbeiten", so that I know what new work will run.
13. As a user, I want the new-work box to say that failed steps can be retried as well when failures exist, so that I
    know the failures are not forgotten.
14. As a user, I want a dialog when two or more kinds of work exist, so that I decide what the run does.
15. As a user, I want a checkbox per kind of work that exists, and none for kinds that do not, so that the dialog only
    offers what can happen.
16. As a user, I want all checkboxes ticked at first, so that the usual choice is one click.
17. As a user, I want the waiting-changes checkbox to name the count ("3 wartende Änderungen anwenden"), so that I know
    my changes are part of it.
18. As a user, I want "Ausführen" disabled while nothing is ticked, so that I cannot start an empty run.
19. As a user, I want "Abbrechen" to close the dialog without doing anything, so that I can back out.
20. As a user, I want the same dialog from both buttons, so that I learn one rule.
21. As a user, I want no dialog when only one kind of work exists, so that the common case needs no extra click.
22. As a user, I want "only failures" to leave my waiting changes waiting, so that I can retry without handing over
    changes I am still working on.
23. As a user, I want "only failures" to leave new files unprocessed, so that a retry does not start work I did not
    choose.
24. As a user, I want "only new work" to leave failures and waiting changes alone, so that the run does only that.
25. As a user, I want "only waiting changes" to apply them like "Änderungen anwenden", so that both ways mean the same.
26. As a user, I want any combination of the three, so that I decide freely.
27. As a user, I want the progress box to name what I chose ("Verarbeitung läuft … — 2 neue Dateien, fehlgeschlagene
    Schritte"), so that I see my choice was taken.
28. As a user, I want the result box to take over when the run ends, showing success or the failures that remain, so
    that I know whether the retry helped.
29. As a user, I want to retry as often as I like, so that a passing problem does not lock me out.
30. As a user, I want a clear error message when starting fails, so that I know nothing was started.
31. As a user, I want the buttons disabled while my choice is being sent, so that I cannot start twice.
32. As a user, I want the dialog to work with the keyboard and a screen reader, so that I can use it without a mouse
    or without seeing it.

## Implementation Decisions

- **Frontend only where possible, but the run learns the choice.** The existing start endpoint stays; its request
  body carries the choice: `new_work` and `failed` (booleans). Waiting changes are not part of the run request: when
  they are chosen, the frontend also asks for "Änderungen anwenden" through the existing apply endpoint, so both ways
  of applying are one action. Order: apply first, then start, so the applied pages are counted before the run plans.
- **"Verarbeitung starten" event carries the choice.** The press stores the choice in the details of the
  `start_run` event; the press forms a batch only when new work is chosen. The press no longer records an
  `apply_changes` event itself. An event without details (stored before this change) means "new work and failures",
  the old behaviour apart from the changes.
- **The run handler queues only the chosen jobs.** It no longer applies changes itself. New work: `ingest_file` for
  batched files without such a job; `ocr_page` for pages within the page limit without such a job; `embed_page` for
  pages that need an embedding and have no such job; grouping for the windows of the new reads and of read pages
  never grouped (no job, e.g. after a reset). Failures: each of those job types whose latest job failed, plus
  `decide_border` and `assemble_document` whose latest job failed and the windows of pages read again; a run of
  failures only does not group other pages never grouped (2026-12-15). The difference between the two is exactly "no
  job" against "latest job failed", the same `latest_job_status` lookup it uses today.
- **Status tells the page what work exists.** The project status gains the counts the page needs: new files (ready
  files without a batch, plus batched files without an `ingest_file` job), open pages (pages never tried as above;
  the pages to group are counted with the same rule the run plans by, `planned_grouping`, 2026-12-15)
  and whether failures exist (stage failures, document building failures, failed file splitting). Waiting changes
  keep `pages_pending`. These are computed with set-based queries, once per status, not per file or page; the status
  is streamed every second, so the cost matters.
- **The file list.** A file whose splitting failed keeps its status "fehler" in the file list, but the new-work box
  lists only new files; failed files belong to the failure box.
- **The dialog** is a small component of the processing page, shared by both buttons. It gets the kinds of work that
  exist (with their counts and labels) and returns the chosen set. It is a modal dialog with focus on the first
  checkbox, closed by "Abbrechen" or Escape.
- **Confirmation.** The page remembers the last choice it sent and shows it in the progress box while the run is
  running; after reload it shows the plain "Verarbeitung läuft …".

## Testing Decisions

- Tests check behaviour seen from outside: which jobs a run queues and what the page shows and sends, not how the
  code is built.
- **Backend seam: the run, through the engine.** Integration tests record a `start_run` event with a choice and check
  the queued jobs: only new work, only failures, both, the old event without details, and that changes are not
  applied by the run. Prior art: `test_embed.py` and `test_ingest.py` (`press_start`, `record` of `start_run`),
  `test_batches.py` (batch forming).
- **Backend seam: the status.** One integration test per kind of work in the status (new files, open pages,
  failures). Prior art: `test_processing_tree.py`.
- **Frontend seam: the processing page.** Vitest page tests with the mocked api: which box and button show, when the
  dialog opens, what it offers, what is sent for each choice (including apply then start), the confirmation in the
  progress box, the error message. Prior art: `frontend/app/verarbeitung/page.test.tsx`.
- Integration tests run on their own database and Redis database, not the shared default.

## Out of Scope

- Notifications outside the page (email or similar); a later channel.
- A retry limit and a support note; only when roles and a support channel exist.
- Roles; everyone is treated as a customer. The development tool (stage reset) stays as it is.
- Retrying single stages or single pages from the page.
- The other items of T-43 (file list during upload, one select control, refused files).

## Further Notes

- Q1 first decided "frontend only"; Q8 to Q12 reversed it because a retry must be able to leave waiting changes
  alone, which the run could not before.
- Glossary suggestion (needs approval): **Retry** (erneuter Versuch) — the user action that queues a new job for each
  job whose latest attempt failed; unlike an **attempt**, which the engine makes by itself. **New work** — files and
  pages never tried, including pages that come within the page limit later.
