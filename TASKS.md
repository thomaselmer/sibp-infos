# Tasks — paragraph82b

Progress tracker only; keeps the next session oriented. Done keeps the last 10 entries.
Format and rules: "Tasks" in `AGENTS.md`.

## In progress
- [ ] T-67 Task tracker checks and guards, standalone (ADR-paragraph-82b-0010) — started 2026-12-07
  Spec: `docs/Tracker_Takeover.md` (grilled with Andreas 2026-12-07/08, decisions 1–11)
  Next: T-83 and T-84 merged on `andreas-t67`; review fixes, then Andreas decides merge and push
  Scope: vendor the checker into `tools/` with `SOURCE.md`; pre-commit hook; status gate (`[status: ...]` replaces `[ready-for-agent]`, spec header status); spawn and merge guards
  Scope: claim/close/parent rules in `AGENTS.md` and `docs/agents/issue-tracker.md`; migrate tickets T-52 to T-66 and their specs (no status header yet) and the lines over 300 characters
  Decision: "paragraph should take over everythin" (Andreas, 2026-12-07 13:49; scope: all tracker checks, status gate and guards; end: none stated)
  Instruction: "ok" (Andreas, 2026-12-08; scope: T-83: T-78 to T-80 plain tasks, T-62 to T-64 spec status lines stay as history, T-83's extra migration choices accepted; end: T-67 done)
- [ ] T-83 [status: ready] Tracker copy and task-list migration (T-67, spec `docs/Tracker_Takeover.md`; the offered install and guard change in Andreas's own tooling are pushed) — started 2026-12-08
  Verified: offered install on a temporary clone with a worktree (files git-ignored, clone stays clean, Codex /hooks step printed); pre-commit in the worktree refused a stale `Blocked by`, passed a clean commit (2026-12-08)
- [ ] T-84 [status: ready] Rules text and README entry (T-67, spec `docs/Tracker_Takeover.md`) — started 2026-12-08
- [ ] T-21 Slice "Dokumente bilden": `decide_border` and `assemble_document` with the tier limit, the "Dokumente" view on the processing page, split and join with "Vorschlag" (takes slice 4 from T-22; builds on T-47 to T-51) — spec in `docs/Grouping_and_Classification.md` — started 2026-12-07
  Decided: "yes leave them until the run" (Andreas, 2026-12-07; the weak-input weights stay 0 until the golden comparison measures borders with and without them)
  Next: T-53 and T-54 pushed (source `fa7a518`, `4b5a137`); Andreas tries the documents view on dev; weak-input weights stay 0 until the first golden comparison (T-58); Thomas confirms the PDF deviation (A03) and the correction workflow before prod; full note in `docs/TASKS_Details.md`
- [ ] T-10 Uploads survive interruptions: clear progress, warning before leaving, continue by name and size without duplicates, clean up abandoned uploads — started 2026-11-23
  Next: tried on dev, works (Andreas, 2026-12-07); made faster on his wish (submodule branch `andreas-upload-gone`, `c2f0ffb`, `c99b8cf`; reviewed, not merged); Andreas: merge, push, try on dev, then done; full note in `docs/TASKS_Details.md`
- [ ] T-9 Container images and a distributed deployment: workers on a remote host via SSH tunnel (stopover), then hosts by role on the office network with automatic deploy from self-hosted runners (target) — started 2026-11-23
  Next: first automatic deploy to the core host green (runner on the core host, `P82B_CORE_HOST` set, `.env` at the runner's `~/paragraph82b-dev.env`); submodule pushed up to `5c162af` and deployed from `andreas` (for now); left: merge `andreas` into `dev`, then switch the deploy job to `dev`
- [ ] T-4 Proof of concept of the processing in the source submodule — thin slice first, measured against the golden dataset (`docs/Architecture.md`) — started 2026-11-18
  Next: job pool, ingest_file, api and frontend built; ocr_page and the stage reset (development tool) built (submodule `e5c3b95`); next: first run on the golden dataset, Andreas reviews the results and reports findings in the terminal; stage 2 fallback (result too weak) still open
- [ ] T-3 Software architecture for the MVP, platform-wide — `docs/Architecture.md` (end result + history), decisions one by one with Andreas; data model also as `docs/Data_Model.md` — started 2026-11-18
  Next: architecture for the processing unit complete; ADRs 0002–0006 accepted (2026-12-07), 0007 waits for T-44, 0008 for the discussion of encryption; golden dataset format when Andreas says it is ready; full note in `docs/TASKS_Details.md`
- [ ] T-1 Data model for the clean start — `docs/Data_Model.html` (v32), no open questions for the scope up to key info extraction; deviations from the concept wait for Thomas — started 2026-11-16
  Next: settle the deviations from the concept with Thomas; also pricing (D19) and plan names (D16) for the tiers

## Blocked
- [ ] T-46 Processing page: the user changes a page's classification (explorer tree by batch and folder, classification dot, "Änderungen anwenden"); first slice of the redesign in `docs/Processing_Page_Redesign.md` — started 2026-12-03
  Next: T-47 to T-51 done and on dev (submodule `4193344`); review fixes from the dev test on 2026-12-07 included
  Question (Thomas): does the correction workflow (change a page's classification, "Vorschlag", "Änderungen anwenden") work as built, so it can go to prod?

## Open
- [ ] T-82 `scripts/checks.sh` runs side by side: each run gets a compose project and ports of its own instead of the fixed `p82b-ci` on 15432, 16379, 13900, which a second run tears down at its start (T-71 retro follow-up, 2026-12-08); keep the deploy workflow and `readme.md` in step
  Instruction: "yes register it as a task" (Andreas, 2026-12-08; scope: register T-82 only, not build it; end: registered)
- [ ] T-72 Diagnose the flaky tests: grouping retry (`test_one_retry_recovers_grouping_with_a_distant_ingest_failure[assemble_document]`, older than T-53) and pool semaphore (`test_semaphore_heartbeat_keeps_the_slot`, T-54 retro) — ticket in `docs/Flaky_Grouping_Retry_Test.md`
- [ ] T-78 Bug: the `api` fixture of the integration tests runs the app startup on the database `DATABASE_NAME` instead of the test database (T-54 retro, 2026-12-08); full text in `docs/TASKS_Details.md`
- [ ] T-79 Integration tests lock their test database (PostgreSQL advisory lock) and their Redis database (`SET NX` key, renewed) at session start and stop at once when another run holds it (T-54 and T-70 retros, 2026-12-08); full text in `docs/TASKS_Details.md`
  Instruction: "yes 1 and 2" (Andreas, 2026-12-08; scope: T-70 retro: register the Redis lock (2) as part of T-79; (1) is covered by T-82; end: registered)
- [ ] T-80 One named function for "a page without an `ocr_page` job lies beyond the tier limit", used by `decide_border` and both planners in `pipeline/grouping.py` instead of three inferences (T-54 retro, 2026-12-08)
- [ ] T-55 [status: ready] Split and join with "Vorschlag", user borders as correction rows (T-21, spec `docs/Grouping_and_Classification.md`)
- [ ] T-56 [status: ready] Classification changes move borders (T-21, spec `docs/Grouping_and_Classification.md`) — Blocked by: T-55
- [ ] T-57 [status: ready] Resets remove documents, corrections stay (T-21, spec `docs/Grouping_and_Classification.md`; amended for ADR 0009) — Blocked by: T-55
- [ ] T-58 [side-tool] [status: ready] Border measures in the golden comparison, in `tools/golden` (T-21, spec `docs/Grouping_and_Classification.md`)
- [ ] T-73 A per-page "reviewed" mark, so an uncorrected suggestion counts as a known value in an export (T-65 Q5: "a now b later", Andreas, 2026-12-07)
- [ ] T-44 Fair queues per project and all resources busy at once (Andreas, 2026-11-26): grill the design with Andreas first (skill `grilling`), then plan; `project_cap` becomes only a memory guard; ADR-paragraph-82b-0007 stays Proposed until decided; design notes in `docs/TASKS_Details.md`
- [ ] T-43 Upload page, seen during the golden upload on dev (Andreas, 2026-11-26): list stays old until the upload ends; two redundant select buttons; refused and skipped files shown nowhere; failed jobs cannot be retried (moved to T-71); full text in `docs/TASKS_Details.md`
- [ ] T-32 Certificate and address for dev: Let's Encrypt via DNS challenge (provider, token) instead of Caddy's own authority, DNS entry for the address (left open in T-11)
- [ ] T-26 Paged, collapsible groups: files by status on the upload page, pages by classification on the processing page, api paging and group filters — plan in `docs/Previews_and_Paging.md`; after T-19 (batches, paths, `PAGE.sequence`) and T-18 Q11 (document view)
- [ ] T-27 Files before processing: one WebP preview per file, removal of a file before processing; same file table as T-26, build together; workflow to be confirmed by Thomas; full text in `docs/TASKS_Details.md`
- [ ] T-22 Upload into an existing document (from T-19); slice 4 itself moved into T-21 (2026-12-07) — needs T-21 — `docs/Grouping_and_Classification.md`; also a second grouping measure in the golden test (`docs/Golden_Tests.md`); full text in `docs/TASKS_Details.md`
- [ ] T-23 Slice 5: `find_sections` with `DOCUMENT_FEATURES` — needs T-21 — `docs/Grouping_and_Classification.md`
- [ ] T-24 Slice 6: `classify_document`, `check_reference_numbers`, `NOTE` — needs T-23 — `docs/Grouping_and_Classification.md`; also: the golden test measures this stage a second time on golden documents built from the labels (`docs/Golden_Tests.md`)
- [ ] T-25 Slice 7: duplicate checks for files, pages and documents, reusing `NOTE` — needs T-24 — `docs/Grouping_and_Classification.md`; takes T-14 and T-15
- [ ] T-7 Fill in `config/prod.yaml` in the source submodule before the first deployment (left empty on purpose, 2026-11-23; `dev.yaml` filled in T-9)

## Done
- [x] T-70 [status: ready] Waiting changes findable — done 2026-12-08 — clock on waiting pages, waiting counts on every node (a main document with its attachments), "N wartend · anzeigen" opens them, both views; source `239a075`, pushed (deploy to dev)
  Spec: `docs/Waiting_Changes.md`
  Decided: "1 yes 2 keep" (Andreas, 2026-12-08; a main document's "geändert" and waiting counts include its attachments; the link keeps scrolling the "Seiten" card into view)
  Instruction: "merge push and cleanup" (Andreas, 2026-12-08; scope: T-70 finish: merge `andreas-t70` into `andreas` in both repositories, push, remove the T-70 worktrees, branches and test database; end: this session)
  Instruction: "yes to both" (Andreas, 2026-12-08; scope: T-70 finish: add the FEATURES entry, run the retro; end: this session)
- [x] T-81 Test runner for worktrees — done 2026-12-08 — `scripts/test.sh <name> <redis-db>`: own database and Redis database (1 to 13), refuses one another run uses; source `andreas-t81` `07fcd27`, reviewed, not merged; no feature (developer tool); full text in `docs/TASKS_Details.md`
  Instruction: "only make suggestion a" (Andreas, 2026-12-08; scope: T-71 retro: build 1A only, not 1B, 2, 3, 4; end: T-81 done)
- [x] T-71 Retry failed jobs and choose what a run does — done 2026-12-08 — "Fehlgeschlagene erneut versuchen", run choice dialog, runs never apply changes (spec `docs/Retry_and_Run_Choice.md`, source `de4016f`, pushed); full text in `docs/TASKS_Details.md`
  Instruction: "make glossary features and merge and push" (Andreas, 2026-12-08; scope: T-71 finish: glossary terms New work and Retry, FEATURES entry, merge `andreas-t71` into `andreas` in both repositories, push the source (deploys to dev); end: done)
- [x] T-61 Corrections as data — done 2026-12-08 — tickets T-62 to T-66 built: corrections survive resets, suggestions carry their model, two tuning switches, project export, side tools read it; Thomas still confirms against D02 before prod (tracked in T-21)
  Instruction: "thomas is still needed but for me i can close it" (Andreas, 2026-12-08; scope: close T-61; end: done)
  Instruction: "ok for now keep the learning out" (Andreas, 2026-12-03 13:45; scope: corrections are not used to learn weights; end: until he lifts it)
- [x] T-77 The converter reports corrections that do not reach the reference — done 2026-12-08 — a correction on a page the converter cannot place (unmatched, unmapped, uploaded or on the share twice) is listed by page id under `corrections_not_in_reference`
  Instruction: "merge and remove the worktrees" (Andreas, 2026-12-08; scope: T-66/T-77 finish: merge `andreas-t77` into `andreas`, remove the session's worktree; end: done)
  Instruction: "skip the retro" (Andreas, 2026-12-08; scope: the retro step for T-66 and T-77; end: done)
- [x] T-66 [status: ready] Compare reads the export — done 2026-12-08 — the golden converter and compare read `app.tools.export_reference` files instead of a dump (dump reader, Docker and psycopg gone); corrections go on top of the reference, the suggestion is measured, models are listed
  Spec: `docs/Corrections_as_Data.md`
  Instruction: "yes to 1 2 3 explain 4" (Andreas, 2026-12-08; scope: T-66 finish: merge `andreas-t66` into `andreas`, FEATURES line, republish `Architecture.html` (v48); explain only the gap for dropped corrections; end: done)
  Instruction: "skip the retro" (Andreas, 2026-12-08; scope: the retro step for T-66 and T-77; end: done)
- [x] T-54 [status: ready] "Ohne Dokument" and the tier cut — done 2026-12-08 — each batch ends with its pages without a document and their reason; "über dem Tarif" one flag without count; cut at the last border decided on read pages; source `4b5a137`, pushed to dev
  Spec: `docs/Grouping_and_Classification.md`
  Decided: "id take the last border which was fully decideable with all read pages," (Andreas, 2026-12-07 23:43 CET; the tier cut is the last border whose whole window is read; a border whose window reaches past the limit waits for a larger tier)
  Instruction: "i accept, you can merge and pusn" (Andreas, 2026-12-07 23:59 CET; scope: T-54 finish: merge `andreas-t54` into `andreas` in both repositories and push; end: this session)
  Instruction: "yes and run retor" (Andreas, 2026-12-08; scope: T-54 finish: add the FEATURES entry, run the retro; end: this session)
  Instruction: "do it as proposed but add 6 to t72" (Andreas, 2026-12-08 00:15 CET; scope and end in `docs/TASKS_Details.md`; T-54 retro)
  Retro done: deploy checks are `scripts/checks.sh` in the source (`20d46c5`, pushed to dev 2026-12-08), called by `deploy-dev.yaml`
- [x] T-65 [status: ready] Export a project as a reference dataset — done 2026-12-07 — `app.tools.export_reference` writes one CSV row per page (correction else suggestion, model, suggested document, ids), only where tuning is allowed and the project agrees; source `0a67c32`, pushed (deploy to dev)
  Spec: `docs/Corrections_as_Data.md`
  Instruction: "merge and push" (Andreas, 2026-12-07; scope: T-65 finish: merge `andreas-t65` into `andreas` in both repositories and push; end: done)
  Instruction: "yes to both" (Andreas, 2026-12-08; scope: T-65 finish: add the FEATURES entry, remove its worktrees, branches and test databases; end: done)
- [x] T-69 CI runs the integration tests and frontend checks before deploying — done 2026-12-07 — a `checks` job on any dev host gates every deploy: lint, unit, integration tests on their own PostgreSQL/Redis/Garage (`p82b-ci`), `tsc`, `vitest`; tests need no model key; source `384da5f`, pushed
  Instruction: "do 1A, 2 and 3" (Andreas, 2026-12-07; scope: T-69 open points: checks job, clear runner variables, one test database fixture; end: done)
  Instruction: "yes register it, merge and push", "also cleanup" (Andreas, 2026-12-07 23:45 CET; scope: T-69 finish; the flaky test was already T-72, so nothing new registered; end: done)
- [x] T-63 Suggestions carry their model — done 2026-12-07 — `PAGE.classification_model` written by `ocr_page`, cleared by a reset, copied into new corrections; source `fa7a518`, merged into `andreas`, data model v51
