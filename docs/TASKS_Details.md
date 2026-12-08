# Task details

Long notes moved out of `TASKS.md` (lines over 300 characters), one section per task, text unchanged.
`TASKS.md` keeps the short line and points here.

## T-3

Next: architecture for the processing unit complete; object storage Garage decided v26 (built when needed); ADRs 0002–0006 accepted (2026-12-07); 0007 waits for T-44, 0008 for the discussion of encryption (Andreas, 2026-12-07); golden dataset format when Andreas says it is ready; A8, A10, A11 deferred

## T-10

Next: tried on dev, works (Andreas, 2026-12-07); made faster on his wish: "abgebrochen" at once when the page closes or a file fails, timeout 10 s / 30 s, sign of life also from transfer progress (submodule branch `andreas-upload-gone`, `c2f0ffb`, `c99b8cf`; reviewed, not merged); Andreas: merge, push, try on dev, then done

## T-21

Next: T-53 pushed together with T-63 (source `fa7a518`, deploy to dev started 2026-12-07); Andreas tries the documents view on dev; T-54 pushed with source `4b5a137` (2026-12-08); T-58 and T-70 can start, T-55 waits for T-70; weak-input weights stay 0 until the first golden comparison (T-58); Thomas confirms the PDF deviation (A03) and the correction workflow before prod

## T-22

Entry: T-22 Upload into an existing document (from T-19; the user chooses the place, no batch, `PAGE.sequence` in between); slice 4 itself moved into T-21 (2026-12-07) — needs T-21 — `docs/Grouping_and_Classification.md`; also: the golden test measures grouping a second time on golden documents built from the labels (`docs/Golden_Tests.md`; open with I-2)

## T-27

Entry: T-27 Files before processing: one WebP preview per file (first page) made when the upload is confirmed, shown in the file list with the original on click; remove a file before processing (row, original, preview; `storage_used` goes down), processed files not yet; names of skipped files shown (moved to T-43) — same file table as T-26, build together; workflow to be confirmed by Thomas; open: removing a processed file (block, or remove its pages and results like a reset)

## T-43

Entry: T-43 Upload page, seen during the golden upload on dev (Andreas, 2026-11-26): (1) "Ihre Uploads" stays at its old state until the whole upload ends (with ~550 files it looks as if nothing happened); show the files as they arrive, without reloading the list for every file; (2) two select buttons ("Dateien auswählen" in the drop zone, "Ordner auswählen" below) feel redundant; one control for files or a folder; (3) refused files show only in the upload box (a few while uploading, all in the summary) and never in the list, files the browser leaves out (system and hidden files) nowhere; show both, with the reason; takes "names of skipped files shown" from T-27; (4) processing page: after a run with failed jobs there is no way to try them again ("Verarbeitung starten" appears only for new or failed files, a file's status follows only `ingest_file`), and the error count includes failed attempts that later succeeded; offer "Fehlgeschlagene erneut versuchen" (moved to T-71) and count a page as failed only when its last attempt failed (seen when 11 OCR pages failed on NUL and were read again through the api); progress 2026-12-07: a failed attempt that a later one replaced no longer counts as failed (submodule `b9203cd`), "Fehlgeschlagene erneut versuchen" still open

## T-44

Entry: T-44 Fair queues per project and all resources busy at once (Andreas, 2026-11-26, after the golden run on dev ran stage by stage): grill the design with Andreas first (skill `grilling`), then plan — each lane holds one queue per project in Redis, workers take from the projects in turn (a ring per priority, FAST first; delayed jobs skipped); `project_cap` becomes only a memory guard, so ingest and OCR run side by side; a semaphore for the `code` lane (CPU and memory, in config); order within a lane stays first come, first served (no "later stages first", Andreas); not chosen: a cap per lane (A), per-lane caps shared by active projects (B); ADR-paragraph-82b-0007 stays Proposed until this is decided, then its scheduling points are amended (Andreas, 2026-12-07)

## T-54

Instruction: "do it as proposed but add 6 to t72" (Andreas, 2026-12-08 00:15 CET; scope: T-54 retro: tickets T-78 to T-80 (first numbered T-74 to T-76, taken by T-67 and renumbered), flaky pool test into T-72, deploy checks as one script in the source, glossary "Tier cut", memory note on test databases; end: this session)

## T-71

Entry: T-71 Retry failed jobs and choose what a run does — done 2026-12-08 — "Fehlgeschlagene erneut versuchen", run choice dialog, runs never apply changes (spec `docs/Retry_and_Run_Choice.md`, source `de4016f`, pushed); to-tickets left out ("/implement t71", Andreas); open: a failures-only run still plans grouping never tried in complete batches (rare)

## T-78

Entry: T-78 [ready-for-agent] Bug: the `api` fixture of the integration tests (`test_uploads.py`, one test in `test_embed.py`) runs the app startup, which connects to the database `DATABASE_NAME` instead of the test database `<DATABASE_NAME>_test`: a normal run writes into the local `app` database, and with a database name of its own (parallel sessions) 14 tests error with "user_account does not exist" (T-54 retro, 2026-12-08)

## T-79

Entry: T-79 [ready-for-agent] Integration tests take a PostgreSQL advisory lock on their test database at session start and stop at once with "test database in use by another run", so two runs on one database never break each other (T-54 retro, 2026-12-08); likewise a key held in the run's Redis database for the whole run (`SET NX` with a time limit, renewed), so a second run on the same Redis database stops at once too (T-70 retro: two sessions on Redis DB 9 broke 16 tests; `scripts/test.sh` checks only at start)

## T-81

Entry: T-81 Test runner for worktrees — done 2026-12-08 — `scripts/test.sh <name> <redis-db>`: own database and Redis database (1 to 13), creates the database, only service settings from `.env` into the environment, refuses one another run uses; source `andreas-t81` `07fcd27`, reviewed, not merged; no feature (developer tool)
