# Tasks — paragraph82b

Progress tracker only; keeps the next session oriented. Done keeps the last 10 entries.
Format and rules: "Tasks" in `AGENTS.md`.

## In progress
- [ ] T-54 "Ohne Dokument" and the tier cut (T-21, ticket in `docs/Grouping_and_Classification.md`) — started 2026-12-07
  Decided: "id take the last border which was fully decideable with all read pages," (Andreas, 2026-12-07 23:43 CET; the tier cut is the last border whose whole window is read; a border whose window reaches past the limit waits for a larger tier)
  Next: built on source branch `andreas-t54` (`fd73bff`, not merged); Andreas confirms "über dem Tarif" as one flag without listing pages past the cut, then merge, FEATURES entry
- [ ] T-21 [ready-for-agent] Slice "Dokumente bilden": `decide_border` and `assemble_document` with the tier limit, the "Dokumente" view on the processing page, split and join with "Vorschlag" (takes slice 4 from T-22; builds on T-47 to T-51) — spec in `docs/Grouping_and_Classification.md` — started 2026-12-07
  Decided: "yes leave them until the run" (Andreas, 2026-12-07; the weak-input weights stay 0 until the golden comparison measures borders with and without them)
  Next: T-53 pushed together with T-63 (source `fa7a518`, deploy to dev started 2026-12-07); Andreas tries the documents view on dev; T-54 and T-58 can start, T-55 waits for T-70; weak-input weights stay 0 until the first golden comparison (T-58); Thomas confirms the PDF deviation (A03) and the correction workflow before prod
- [ ] T-10 Uploads survive interruptions: clear progress, warning before leaving, continue by name and size without duplicates, clean up abandoned uploads — started 2026-11-23
  Next: tried on dev, works (Andreas, 2026-12-07); made faster on his wish: "abgebrochen" at once when the page closes or a file fails, timeout 10 s / 30 s, sign of life also from transfer progress (submodule branch `andreas-upload-gone`, `c2f0ffb`, `c99b8cf`; reviewed, not merged); Andreas: merge, push, try on dev, then done
- [ ] T-9 Container images and a distributed deployment: workers on a remote host via SSH tunnel (stopover), then hosts by role on the office network with automatic deploy from self-hosted runners (target) — started 2026-11-23
  Next: first automatic deploy to the core host green (runner on the core host, `P82B_CORE_HOST` set, `.env` at the runner's `~/paragraph82b-dev.env`); submodule pushed up to `5c162af` and deployed from `andreas` (for now); left: merge `andreas` into `dev`, then switch the deploy job to `dev`
- [ ] T-4 Proof of concept of the processing in the source submodule — thin slice first, measured against the golden dataset (`docs/Architecture.md`) — started 2026-11-18
  Next: job pool, ingest_file, api and frontend built; ocr_page and the stage reset (development tool) built (submodule `e5c3b95`); next: first run on the golden dataset, Andreas reviews the results and reports findings in the terminal; stage 2 fallback (result too weak) still open
- [ ] T-3 Software architecture for the MVP, platform-wide — `docs/Architecture.md` (end result + history), decisions one by one with Andreas; data model also as `docs/Data_Model.md` — started 2026-11-18
  Next: architecture for the processing unit complete; object storage Garage decided v26 (built when needed); ADRs 0002–0006 accepted (2026-12-07); 0007 waits for T-44, 0008 for the discussion of encryption (Andreas, 2026-12-07); golden dataset format when Andreas says it is ready; A8, A10, A11 deferred
- [ ] T-1 Data model for the clean start — `docs/Data_Model.html` (v32), no open questions for the scope up to key info extraction; deviations from the concept wait for Thomas — started 2026-11-16
  Next: settle the deviations from the concept with Thomas; also pricing (D19) and plan names (D16) for the tiers

## Blocked
- [ ] T-46 [ready-for-agent] Processing page: the user changes a page's classification (explorer tree by batch and folder, classification dot, "Änderungen anwenden"); first slice of the redesign in `docs/Processing_Page_Redesign.md` — started 2026-12-03
  Next: T-47 to T-51 done and on dev (submodule `4193344`); review fixes from the dev test on 2026-12-07 included
  Question (Thomas): does the correction workflow (change a page's classification, "Vorschlag", "Änderungen anwenden") work as built, so it can go to prod?

## Open
- [ ] T-72 [ready-for-agent] Diagnose the flaky grouping retry test (`test_one_retry_recovers_grouping_with_a_distant_ingest_failure[assemble_document]`, older than T-53) — ticket in `docs/Flaky_Grouping_Retry_Test.md`
- [ ] T-70 [ready-for-agent] Waiting changes findable: waiting mark on pages, waiting count on nodes, "N wartend · anzeigen" opens them, both views — spec in `docs/Waiting_Changes.md` — Blocked by: T-54
  Decided (Andreas, 2026-12-07): a page shows the user mark and, independently, a waiting mark (clock, tooltip "Wartet auf „Änderungen anwenden“"); nodes show the "geändert" count and, while above 0, a waiting count
  Decided: a link "N wartend · anzeigen" beside the apply button (the button keeps applying) opens every node with waiting changes; the same mark and count serve borders (T-55); glossary "Waiting change"
- [ ] T-55 [ready-for-agent] Split and join with "Vorschlag", user borders as correction rows (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-70
- [ ] T-56 [ready-for-agent] Classification changes move borders (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-55
- [ ] T-57 [ready-for-agent] Resets remove documents, corrections stay (T-21, ticket in `docs/Grouping_and_Classification.md`; amended for ADR 0009) — Blocked by: T-55
- [ ] T-58 [side-tool] [ready-for-agent] Border measures in the golden comparison, in `tools/golden` (T-21, ticket in `docs/Grouping_and_Classification.md`)
- [ ] T-61 [ready-for-agent] Corrections as data: one current row per corrected object and kind, kept through reruns and resets (reverses T-51; Thomas confirms against D02), tuning switches per environment and project, export as reference dataset — spec in `docs/Corrections_as_Data.md`, decisions in I-2, ADR-paragraph-82b-0009 (Accepted); tickets T-62 to T-66
  Instruction: "ok for now keep the learning out" (Andreas, 2026-12-03 13:45; scope: corrections are not used to learn weights; end: until he lifts it)
- [ ] T-73 A per-page "reviewed" mark, so an uncorrected suggestion counts as a known value in an export (T-65 Q5: "a now b later", Andreas, 2026-12-07)
- [ ] T-66 [side-tool] [ready-for-agent] Compare reads the export (T-61, ticket in `docs/Corrections_as_Data.md`)
- [ ] T-67 Task tracker checks and guards, standalone (ADR-paragraph-82b-0010) — waits for the portable checker (Andreas builds it in his own tooling)
  Scope: vendor the checker into `tools/` with `SOURCE.md`; pre-commit hook; status gate (`[status: ...]` replaces `[ready-for-agent]`, spec header status); spawn and merge guards
  Scope: claim/close/parent rules in `AGENTS.md` and `docs/agents/issue-tracker.md`; migrate tickets T-52 to T-66 and their specs (no status header yet) and the lines over 300 characters
  Decision: "paragraph should take over everythin" (Andreas, 2026-12-07 13:49; scope: all tracker checks, status gate and guards; end: none stated)
- [ ] T-44 Fair queues per project and all resources busy at once (Andreas, 2026-11-26, after the golden run on dev ran stage by stage): grill the design with Andreas first (skill `grilling`), then plan — each lane holds one queue per project in Redis, workers take from the projects in turn (a ring per priority, FAST first; delayed jobs skipped); `project_cap` becomes only a memory guard, so ingest and OCR run side by side; a semaphore for the `code` lane (CPU and memory, in config); order within a lane stays first come, first served (no "later stages first", Andreas); not chosen: a cap per lane (A), per-lane caps shared by active projects (B); ADR-paragraph-82b-0007 stays Proposed until this is decided, then its scheduling points are amended (Andreas, 2026-12-07)
- [ ] T-43 Upload page, seen during the golden upload on dev (Andreas, 2026-11-26): (1) "Ihre Uploads" stays at its old state until the whole upload ends (with ~550 files it looks as if nothing happened); show the files as they arrive, without reloading the list for every file; (2) two select buttons ("Dateien auswählen" in the drop zone, "Ordner auswählen" below) feel redundant; one control for files or a folder; (3) refused files show only in the upload box (a few while uploading, all in the summary) and never in the list, files the browser leaves out (system and hidden files) nowhere; show both, with the reason; takes "names of skipped files shown" from T-27; (4) processing page: after a run with failed jobs there is no way to try them again ("Verarbeitung starten" appears only for new or failed files, a file's status follows only `ingest_file`), and the error count includes failed attempts that later succeeded; offer "Fehlgeschlagene erneut versuchen" and count a page as failed only when its last attempt failed (seen when 11 OCR pages failed on NUL and were read again through the api); progress 2026-12-07: a failed attempt that a later one replaced no longer counts as failed (submodule `b9203cd`), "Fehlgeschlagene erneut versuchen" still open
- [ ] T-32 Certificate and address for dev: Let's Encrypt via DNS challenge (provider, token) instead of Caddy's own authority, DNS entry for the address (left open in T-11)
- [ ] T-26 Paged, collapsible groups: files by status on the upload page, pages by classification on the processing page, api paging and group filters — plan in `docs/Previews_and_Paging.md`; after T-19 (batches, paths, `PAGE.sequence`) and T-18 Q11 (document view)
- [ ] T-27 Files before processing: one WebP preview per file (first page) made when the upload is confirmed, shown in the file list with the original on click; remove a file before processing (row, original, preview; `storage_used` goes down), processed files not yet; names of skipped files shown (moved to T-43) — same file table as T-26, build together; workflow to be confirmed by Thomas; open: removing a processed file (block, or remove its pages and results like a reset)
- [ ] T-22 Upload into an existing document (from T-19; the user chooses the place, no batch, `PAGE.sequence` in between); slice 4 itself moved into T-21 (2026-12-07) — needs T-21 — `docs/Grouping_and_Classification.md`; also: the golden test measures grouping a second time on golden documents built from the labels (`docs/Golden_Tests.md`; open with I-2)
- [ ] T-23 Slice 5: `find_sections` with `DOCUMENT_FEATURES` — needs T-21 — `docs/Grouping_and_Classification.md`
- [ ] T-24 Slice 6: `classify_document`, `check_reference_numbers`, `NOTE` — needs T-23 — `docs/Grouping_and_Classification.md`; also: the golden test measures this stage a second time on golden documents built from the labels (`docs/Golden_Tests.md`)
- [ ] T-25 Slice 7: duplicate checks for files, pages and documents, reusing `NOTE` — needs T-24 — `docs/Grouping_and_Classification.md`; takes T-14 and T-15
- [ ] T-7 Fill in `config/prod.yaml` in the source submodule before the first deployment (left empty on purpose, 2026-11-23; `dev.yaml` filled in T-9)

## Done
- [x] T-65 Export a project as a reference dataset — done 2026-12-07 — `app.tools.export_reference` writes one CSV row per page (correction else suggestion, model, suggested document, ids), only where tuning is allowed and the project agrees; source `0a67c32`, pushed (deploy to dev)
  Instruction: "merge and push" (Andreas, 2026-12-07; scope: T-65 finish: merge `andreas-t65` into `andreas` in both repositories and push; end: done)
- [x] T-69 CI runs the integration tests and frontend checks before deploying — done 2026-12-07 — a `checks` job on any dev host gates every deploy: lint, unit, integration tests on their own PostgreSQL/Redis/Garage (`p82b-ci`), `tsc`, `vitest`; tests need no model key; source `384da5f`, pushed
  Instruction: "do 1A, 2 and 3" (Andreas, 2026-12-07; scope: T-69 open points: checks job, clear runner variables, one test database fixture; end: done)
  Instruction: "yes register it, merge and push", "also cleanup" (Andreas, 2026-12-07 23:45 CET; scope: T-69 finish; the flaky test was already T-72, so nothing new registered; end: done)
- [x] T-63 Suggestions carry their model — done 2026-12-07 — `PAGE.classification_model` written by `ocr_page`, cleared by a reset, copied into new corrections; source `fa7a518`, merged into `andreas`, data model v51
- [x] T-53 Fixed borders, weak inputs and attachments — done 2026-12-07 — PDF start/end and process/keep changes are fixed borders, discard pages skipped and in no document, weak inputs in config (weights 0 until Andreas sets them), keep documents nested under their process document; source `2f2d4d9`, data model v50
  Instruction: "yes merge them, yes for features, update the artifact as well" (Andreas, 2026-12-07 22:36 CET; scope: T-53 finish: merge `andreas-t53` into `andreas` in both repositories, add the FEATURES entry, republish the data model artifact; end: this session)
  Instruction: "leave out the retro and clean up" (Andreas, 2026-12-07 23:12 CET; scope: T-53 finish: no retro, remove its worktrees, branches and test database; end: this session)
- [x] T-64 Switches for tuning with corrections — done 2026-12-07 — `tuning_with_corrections` setting (off, prod refuses), `project.agrees_to_tuning` and `app.tools.set_tuning`; source `4399efe`, merged after T-62 (migration follows T-62's), data model v49
- [x] T-62 Corrections survive a reset (tracer) — done 2026-12-07 — CORRECTION table replaces the page's user classification; resets keep corrections, applied state and waiting marks; source `7d620af`, data model v48
  Instruction: "1 2 and 3" (Andreas, 2026-12-07 15:46 CET; scope: T-62 finish: add the FEATURES entry, merge `andreas-t62` into `andreas`, leave out the retro; end: this session)
- [x] T-52 Documents in the "Dokumente" view (tracer) — done 2026-12-07 — borders, document assembly and view; source `8eac7f0`, data model v47
- [x] T-68 Apply golden cleanup retrospective — done 2026-12-07 — agreed workflow guidance added; mixed grouping fixed on `andreas-t60`
  Instruction: "1 yes, 2 yes, 3 i dont think thats necessary, 4 yes, 5 yes" (Andreas, 2026-12-07 14:34 CET; scope: retrospective improvements; end: this session).
- [x] T-60 Golden cleanup — done 2026-12-07 — converter and comparison side tools, local dump reader, independent recordings setting and source cleanup; reviewed and tested
- [x] T-45 Golden comparison from dev dumps — done 2026-12-07 — replaced by the T-60 comparison side tool
