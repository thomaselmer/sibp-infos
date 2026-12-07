# Tasks — paragraph82b

Progress tracker only; keeps the next session oriented. Done keeps the last 10 entries.
Format and rules: "Tasks" in `AGENTS.md`.

## In progress
- [ ] T-52 [ready-for-agent] Documents in the "Dokumente" view (tracer) — started 2026-12-07
  Next: finish second review and full validation, conduct retro, update FEATURES and commit the project documents; source branch `andreas-t52` at `8eac7f0`
  Instruction: "below 0.7 but make it configurable" (Andreas, 2026-12-07 11:15 CET; scope: unsure border cutoff; end: session)
- [ ] T-21 [ready-for-agent] Slice "Dokumente bilden": `decide_border` and `assemble_document` with the tier limit, the "Dokumente" view on the processing page, split and join with "Vorschlag" (takes slice 4 from T-22; builds on T-47 to T-51) — spec in `docs/Grouping_and_Classification.md` — started 2026-12-07
  Next: tickets T-52 to T-58 written; build T-52 once T-47 is merged; Thomas confirms the PDF deviation (A03) and the correction workflow before prod
- [ ] T-45 Golden comparison from dev dumps: process on dev, dump to `ds_snapshots`, compare locally against the golden folders, tweak and rerun (replaces the separate golden stack of T-34/T-42; see I-2) — started 2026-12-03
  Next: compare command built (`tests.support.golden_compare`, submodule branch `andreas-modes-readme`, `436d02e`; readme `966d3f3`), baseline compared; `ds_labels/types.csv` with the starting values ("labels are fine", Andreas 2026-12-03); Andreas: review the baseline numbers, decide the first slice; decisions in I-2
  Instruction: "ok for now keep the learning out" (Andreas, 2026-12-03 13:45; scope: corrections are not used to learn weights; end: until he lifts it)
- [ ] T-34 Golden tests with labels and approved results — started 2026-11-26
  Next: built and on `origin/andreas` (merge `44640c5`), with T-37 to T-41; T-42 dropped (replaced by T-45, Andreas 2026-12-07); left: remove T-42's own stack (`.github/workflows/golden.yaml`, `scripts/golden-run.sh`) and decide under I-2 what of the golden tooling stays in the source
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
- [ ] T-53 [ready-for-agent] Fixed borders, weak inputs and attachments (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-52
- [ ] T-54 [ready-for-agent] "Ohne Dokument" and the tier cut (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-53
- [ ] T-55 [ready-for-agent] Split and join with "Vorschlag" (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-53, T-50
- [ ] T-56 [ready-for-agent] Classification changes move borders (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-55
- [ ] T-57 [ready-for-agent] Resets remove documents and corrections (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-55, T-51
- [ ] T-58 [ready-for-agent] Border measures in the golden comparison (T-21, ticket in `docs/Grouping_and_Classification.md`) — Blocked by: T-53
- [ ] T-60 [side-tool] [ready-for-agent] Golden cleanup: compare, measures and golden converter to `tools/` in this repository; golden-only code, configs and the own stack out of the source; recordings folder as its own setting; docs (`Golden_Tests.md`, Architecture section 11, `AGENTS.md`) — takes T-34 and T-45; spec in `docs/Golden_Cleanup.md`, decisions in I-2
- [ ] T-61 [ready-for-agent] Corrections as data: one current row per corrected object and kind, kept through reruns and resets (reverses T-51; Thomas confirms against D02), tuning switches per environment and project, export as reference dataset — spec in `docs/Corrections_as_Data.md`, decisions in I-2, ADR-paragraph-82b-0009 (Proposed); tickets T-62 to T-66 — Blocked by: T-60
- [ ] T-62 [ready-for-agent] Corrections survive a reset (tracer) (T-61, ticket in `docs/Corrections_as_Data.md`) — Blocked by: T-60
- [ ] T-63 [ready-for-agent] Suggestions carry their model (T-61, ticket in `docs/Corrections_as_Data.md`) — Blocked by: T-62
- [ ] T-64 [ready-for-agent] Switches for tuning with corrections (T-61, ticket in `docs/Corrections_as_Data.md`) — Blocked by: T-60
- [ ] T-65 [ready-for-agent] Export a project as a reference dataset (T-61, ticket in `docs/Corrections_as_Data.md`) — Blocked by: T-63, T-64, T-60
- [ ] T-66 [side-tool] [ready-for-agent] Compare reads the export (T-61, ticket in `docs/Corrections_as_Data.md`) — Blocked by: T-65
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
- [x] T-59 Golden cleanup: product features vs side tools — done 2026-12-07 — grilled in three rounds: decisions in I-2, glossary (suggestion, correction, reference dataset, side tool), ADR-paragraph-82b-0009 Proposed; work in T-60 and T-61
- [x] T-42 Manual golden replay workflow — done 2026-12-07 — dropped: replaced by T-45, no own stack (Andreas); its code is removed under T-34
- [x] T-41 Findings table and anonymous error catalogue — done 2026-12-07 — built, `docs/Error_Catalogue.md` (empty); on `origin/andreas` with T-34
- [x] T-40 Golden run snapshots — done 2026-12-07 — built; on `origin/andreas` with T-34
- [x] T-39 Page-order proposals and content checks — done 2026-12-07 — built (`32ea1e4`); similarity threshold set after the first golden comparison
- [x] T-38 Golden label proposals and approval — done 2026-12-07 — built except attachment proposals (need T-22); on `origin/andreas` with T-34
- [x] T-37 Measures and report — done 2026-12-07 — built; grouping measured once document results exist (T-22); on `origin/andreas` with T-34
- [x] T-51 Resets remove corrections, with a notice naming the stages — done 2026-12-07 — a reset of reading clears corrections, waiting marks and the applied classification; integration tests pass (submodule `4193344`)
- [x] T-50 Apply changes: rework of what changed pages affect — done 2026-12-07 — pending corrections apply to embeddings and start run (submodule `da9bc48`; data model v46)
- [x] T-49 Change a page's classification, "Vorschlag" and user mark — done 2026-12-07 — corrections saved beside the app suggestion and marked for application (submodule `24385ab`)
