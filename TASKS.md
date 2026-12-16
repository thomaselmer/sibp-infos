# Tasks — paragraph82b

Progress tracker only; keeps the next session oriented. Done keeps the last 10 entries.
Format and rules: "Tasks" in `AGENTS.md`.

## In progress
- [ ] T-58 [side-tool] [status: reviewed docs/Review_T55_T58.md fcee9ef 2026-12-08] [route: /implement-spec] Border measures in the golden comparison, in `tools/golden` (T-21, spec `docs/Grouping_and_Classification.md`) — started 2026-12-08
  Decided (Andreas, 2026-12-14): "a, however it should remove the blocker for 56 and 57" — acceptance moved to the first golden comparison (T-4); T-56, T-57 not blocked by it.
  Next: Andreas accepts after the first golden comparison.
  Spec: T-21
- [ ] T-21 Slice "Dokumente bilden": `decide_border` and `assemble_document` with the tier limit, the "Dokumente" view on the processing page, split and join with "Vorschlag" (takes slice 4 from T-22; builds on T-47 to T-51) — spec in `docs/Grouping_and_Classification.md` — started 2026-12-07
  [spec: ticketed — grilled (docs/Grouping_and_Classification.md, Andreas 2026-12-08)]
  Decided: "yes leave them until the run" (Andreas, 2026-12-07; the weak-input weights stay 0 until the golden comparison measures borders with and without them)
  Decided (Andreas, 2026-12-14): "im fine with t53 and t54" — documents view on dev accepted.
  Decided (Andreas, 2026-12-16 23:16, on the PDF deviation A03): "regarding pdfs splitting is ok" — a PDF may be split into several documents.
  Decided (Andreas, 2026-12-16): correction workflow "ok for now, so no blocker"; the final confirmation by Thomas, also on PDF splitting, is in `docs/Findings_Pool.md`.
  Found (2026-12-16): the export refuses everywhere (`tuning_with_corrections` false, dev too); November recordings look current, replay not tested; compare has an own with/without count only for the folder change, other weak inputs need extra runs with `--against`.
  Next: first golden comparison (T-58), put off by Andreas (2026-12-16, "ill do it later"); suggested: separate local stack in `replay` mode, export switch on by environment variable, Andreas uploads the golden project; sets the weak-input weights, at 0 until then
- [ ] T-9 Container images and a distributed deployment: workers on a remote host via SSH tunnel (stopover), then hosts by role on the office network with automatic deploy from self-hosted runners (target) — started 2026-11-23
  Next: first automatic deploy to the core host green (runner on the core host, `P82B_CORE_HOST` set, `.env` at the runner's `~/paragraph82b-dev.env`); submodule pushed up to `5c162af` and deployed from `andreas` (for now); left: merge `andreas` into `dev`, then switch the deploy job to `dev`
- [ ] T-4 Proof of concept of the processing in the source submodule — thin slice first, measured against the golden dataset (`docs/Architecture.md`) — started 2026-11-18
  Next: job pool, ingest_file, api and frontend built; ocr_page and the stage reset (development tool) built (submodule `e5c3b95`); next: first run on the golden dataset, Andreas reviews the results and reports findings in the terminal; stage 2 fallback (result too weak) still open
- [ ] T-3 Software architecture for the MVP, platform-wide — `docs/Architecture.md` (end result + history), decisions one by one with Andreas; data model also as `docs/Data_Model.md` — started 2026-11-18
  Next: architecture for the processing unit complete; ADRs 0002–0006 accepted (2026-12-07), 0007 waits for T-44, 0008 for the discussion of encryption; golden dataset format when Andreas says it is ready; full note in `docs/TASKS_Details.md`
- [ ] T-1 Data model for the clean start — `docs/Data_Model.html` (v32), no open questions for the scope up to key info extraction; deviations from the concept wait for Thomas — started 2026-11-16
  Next: settle the deviations from the concept with Thomas; also pricing (D19) and plan names (D16) for the tiers
- [ ] T-105 Delete files again from "Ihre Uploads" (Andreas 2026-12-14: "theres a feature missing to delete files again") — started 2026-12-15 [spec: ticketed — grilled (docs/Remove_Files_Grilling.md, Andreas 2026-12-15)]
  Decided: `docs/Data_Model.md` "Remove file", no soft delete, apply collects changes. Grill: where it sits, emptied batch, the waiting row.
  Instruction: "grill T-105 together with T-104 and T-27" (Andreas, 2026-12-15; scope: one grilling, T-27 with its removal part only; end: grilling confirmed)
  Grilling confirmed: "yes, mark the grilling as confirmed" (Andreas, 2026-12-15); record `docs/Remove_Files_Grilling.md` on branch `andreas-t105` (local), idea I-3 there too.
  Spec: `docs/Remove_Files.md` on branch `andreas-t105` (local); Andreas started /to-tickets after the questions on test seams, additions and scenarios, taken as his OK (2026-12-15).
  Tickets (Andreas, 2026-12-15: "yes" to the breakdown): T-108 to T-117 and T-104.
  Next: T-108, T-109, T-110 accepted; T-104, T-111 and T-117 can start.
- [ ] T-46 Processing page: the user changes a page's classification (explorer tree by batch and folder, classification dot, "Änderungen anwenden"); first slice of the redesign in `docs/Processing_Page_Redesign.md` — started 2026-12-03
  Question (Thomas): does the correction workflow (change a page's classification, "Vorschlag", "Änderungen anwenden") work as built, so it can go to prod?
  Decided (Andreas, 2026-12-16): "i think the correction workflow is ok for now, so no blocker but still move a final confirmation in the pool" — the question to Thomas is in `docs/Findings_Pool.md`.
  Next: nothing left to build (T-47 to T-51 done, on dev); Andreas says whether to close it
- [ ] T-104 Abandoned uploads in "Ihre Uploads": a group "Abgebrochen (n)" with "Entfernen" instead of rows waiting for the next upload (Andreas 2026-12-14: "b", after a reload left "Upload abgebrochen" rows) [status: ready] [route: /implement] — started 2026-12-16
  Grilled with T-105 (Andreas, 2026-12-15), record `docs/Remove_Files_Grilling.md`; goes into the spec of T-105.
  Spec: T-105
  Ticket text in `docs/Remove_Files.md`, "T-104".
  Finding (Andreas on dev 2026-12-15, wrapped pills "Upload abgebrochen – Datei erneut auswählen"): "i dont like the wrapping of it", "maybe shorten text".
  So: the row pill reads only "Abgebrochen"; "Datei erneut auswählen" goes once into the group hint; no status pill wraps.
  Andreas 2026-12-15: "yes" — the short "Abgebrochen" pill is done now ahead of T-104 (T-93 session).
  Instruction: "/implement t104" (Andreas, 2026-12-16; scope: T-104 on branch `andreas-t104` in source and main repository, local only; end: reviewed)
  Instruction: "merge and push" (Andreas, 2026-12-17; scope: source `85007b2..8a78419` into `andreas` and pushed to dev, main repository `andreas` merged locally; end: pushed)
  Next: in `andreas` (source `8a78419` pushed 2026-12-17, main repository `b6c4cc3` local); Andreas tries it on dev and accepts. Marker `reviewed` (`docs/Review_T104.md`) waits for a shorter title line (7 characters over).
- [ ] T-124 Tracker copy in `tools/tracker` from ai-workspace db43822: long lines only warn, `task.py reword`, fewer false refusals — started 2026-12-17
  Body: `docs/Tracker_Copy_W108.md`
  Instruction: "yes" (Andreas, 2026-12-17; scope: claim T-124 and build `andreas-t124-tooling` and `andreas-t124` locally, no merge, no push; end: both branches built)
  Next: built: `andreas-t124-tooling` (f2385d3) and `andreas-t124` (rules text), both local; Andreas lands the tooling on `tracker`, then merge `andreas-t124` into `andreas`, check, remove both worktrees, close.

## Blocked

## Open
- [ ] T-96 [status: ready] Move a page with "Verschieben nach …": move correction anchored to a page, placement by number (T-86 slice 2, spec `docs/T-86_Redesign_Spec.md`)
  Spec: T-86
  From T-105 (`docs/Remove_Files.md`, "Moved pages"): removing files or a batch with moved pages; built by whichever comes second.
- [ ] T-97 [status: ready] Select and move several pages; change and move; "Mitnehmen" (T-86 slice 2, spec `docs/T-86_Redesign_Spec.md`)
  Blocked by: T-96
  Spec: T-86
  From T-105: share the selection logic with T-115; whichever comes second reuses it.
- [ ] T-98 [status: ready] Drag and drop with Motion for React; off check with "Dorthin" (T-86 slice 2, spec `docs/T-86_Redesign_Spec.md`)
  Blocked by: T-97
  Spec: T-86
- [ ] T-99 [status: ready] History panel, read only (T-86 slice 2, spec `docs/T-86_Redesign_Spec.md`)
  Blocked by: T-96
  Spec: T-86
  From T-105 (`docs/Remove_Files.md`, "History"): show removals with file name, pages and time, no undo; built by whichever comes second.
- [ ] T-100 [status: ready] Undo with dependent steps (T-86 slice 2, spec `docs/T-86_Redesign_Spec.md`)
  Blocked by: T-99, T-97
  Spec: T-86
- [ ] T-82 `scripts/checks.sh` runs side by side: each run gets a compose project and ports of its own instead of the fixed `p82b-ci` on 15432, 16379, 13900, which a second run tears down at its start (T-71 retro follow-up, 2026-12-08); keep the deploy workflow and `readme.md` in step
  Instruction: "yes register it as a task" (Andreas, 2026-12-08; scope: register T-82 only, not build it; end: registered)
  Also the e2e stack: fixed ports 3083 and 8083, database `app_e2e`, Redis database 14 (border UI retro, Andreas 2026-12-16: "yes, add the rules and register the tickets").
- [ ] T-78 Bug: the `api` fixture of the integration tests runs the app startup on the database `DATABASE_NAME` instead of the test database (T-54 retro, 2026-12-08); full text in `docs/TASKS_Details.md`
- [ ] T-79 Integration tests lock their test database (PostgreSQL advisory lock) and their Redis database (`SET NX` key, renewed) at session start and stop at once when another run holds it (T-54 and T-70 retros, 2026-12-08); full text in `docs/TASKS_Details.md`
  Instruction: "yes 1 and 2" (Andreas, 2026-12-08; scope: T-70 retro: register the Redis lock (2) as part of T-79; (1) is covered by T-82; end: registered)
- [ ] T-80 One named function for "a page without an `ocr_page` job lies beyond the tier limit", used by `decide_border` and both planners in `pipeline/grouping.py` instead of three inferences (T-54 retro, 2026-12-08)
- [ ] T-73 A per-page "reviewed" mark, so an uncorrected suggestion counts as a known value in an export (T-65 Q5: "a now b later", Andreas, 2026-12-07)
- [ ] T-44 Fair queues per project and all resources busy at once (Andreas, 2026-11-26): grill the design with Andreas first (skill `grilling`), then plan; `project_cap` becomes only a memory guard; ADR-paragraph-82b-0007 stays Proposed until decided; design notes in `docs/TASKS_Details.md`
- [ ] T-32 Certificate and address for dev: Let's Encrypt via DNS challenge (provider, token) instead of Caddy's own authority, DNS entry for the address (left open in T-11)
- [ ] T-26 Paged, collapsible groups: files by status on the upload page, pages by classification on the processing page, api paging and group filters — plan in `docs/Previews_and_Paging.md`; after T-19 (batches, paths, `PAGE.sequence`) and T-18 Q11 (document view)
- [ ] T-27 Files before processing: one WebP preview per file, removal of a file before processing; same file table as T-26, build together; workflow to be confirmed by Thomas; full text in `docs/TASKS_Details.md`
  Removal part grilled with T-105 (Andreas, 2026-12-15) and goes into its spec; the previews stay here.
- [ ] T-22 Upload into an existing document (from T-19); slice 4 itself moved into T-21 (2026-12-07) — needs T-21 — `docs/Grouping_and_Classification.md`; also a second grouping measure in the golden test (`docs/Golden_Tests.md`); full text in `docs/TASKS_Details.md`
- [ ] T-23 Slice 5: `find_sections` with `DOCUMENT_FEATURES` — needs T-21 — `docs/Grouping_and_Classification.md`
- [ ] T-24 Slice 6: `classify_document`, `check_reference_numbers`, `NOTE` — needs T-23 — `docs/Grouping_and_Classification.md`; also: the golden test measures this stage a second time on golden documents built from the labels (`docs/Golden_Tests.md`)
- [ ] T-25 Slice 7: duplicate checks for files, pages and documents, reusing `NOTE` — needs T-24 — `docs/Grouping_and_Classification.md`; takes T-14 and T-15
- [ ] T-7 Fill in `config/prod.yaml` in the source submodule before the first deployment (left empty on purpose, 2026-11-23; `dev.yaml` filled in T-9)
- [ ] T-107 Model unavailable: show the waiting, fail "model not found" after max_attempts (needs grilling; changes the fallback rule of 2026-11-23)
  Decided (Andreas, 2026-12-15): "id like c but not today, model is under decision" — C = visible state "Modell nicht erreichbar" plus "not found" counted and failed after max_attempts.
  Origin: dev 2026-12-14, 20 ocr_page jobs put back forever (model gpt-5-mini answers not found, no fallback); run shows "läuft". Model for ocr_page is under decision (Andreas).
  Moved from T-106 (Andreas 2026-12-15: "ja, umziehen"): T-106 was already used for the unsure border plaque (cdf56ff), taken back.
  Decided (Andreas, 2026-12-15): "gpt-6-luna" as ocr_page model (dev, local); source branch `andreas-ocr-model`, not merged.
  gpt-6-luna pushed to dev (source `704ea9c`, "ok", Andreas, 2026-12-15).
  gpt-6-luna reads on dev ("model ok already", Andreas, 2026-12-15); the endless try-later is gone for now, the rule change stays open.
- [ ] T-111 [status: ready] Remove from a started batch: "wird entfernt", list in the dialog, delete and rebuild (T-105, spec `docs/Remove_Files.md`)
  Spec: T-105
- [ ] T-112 [status: ready] Corrections when pages go: splits move, joins lapse, with a notice (T-105, spec `docs/Remove_Files.md`)
  Blocked by: T-111
  Spec: T-105
- [ ] T-113 [status: ready] Remove a whole batch, with a warning of what would be lost (T-105, spec `docs/Remove_Files.md`)
  Blocked by: T-111
  Spec: T-105
- [ ] T-114 [status: ready] Pause and resume a batch: "angehalten", "Fortsetzen" (T-105, spec `docs/Remove_Files.md`)
  Blocked by: T-113
  Spec: T-105
- [ ] T-115 [status: ready] Select several rows with Ctrl, Shift or checkboxes, with a bar at the bottom (T-105, spec `docs/Remove_Files.md`)
  Blocked by: T-113
  Spec: T-105
- [ ] T-116 [status: ready] Limit bar in three parts: read, read and removed, uploaded (T-105, spec `docs/Remove_Files.md`)
  Blocked by: T-111
  Spec: T-105
- [ ] T-117 [status: ready] "Gruppieren nach" menu instead of the switch "Nach Stapel" (T-105, spec `docs/Remove_Files.md`)
  Spec: T-105
  Idea I-4 (`ideas/I-4-state-summary-in-upload-tree.md`): state summary on collapsed rows, same rows as this menu; needs grilling, not part of this ticket (Andreas 2026-12-16).
- [ ] T-119 `scripts/checks.sh --e2e`: also runs the Playwright suite; required before a push that changes `frontend/` (border UI retro)
  About 20 e2e tests were broken from group G on while checks.sh stayed green; the suite takes 6 to 9 minutes.
  When built: name the flag in `AGENTS.md` beside the checks.sh rule, and in `readme.md`.
  Instruction: "yes, add the rules and register the tickets" (Andreas, 2026-12-16; scope: border UI retro, register only, not build; end: registered)
- [ ] T-120 Frontend linter: ESLint with the React hooks rules in `scripts/checks.sh`, typecheck in the commit hook (border UI retro)
  The hook (`.githooks/pre-commit`) checks only the backend; dead frontend code was found only in review.
  Instruction: "yes, add the rules and register the tickets" (Andreas, 2026-12-16; scope: border UI retro, register only, not build; end: registered)
- [ ] T-121 Smaller tier: a run groups pages read earlier beyond the page limit without offering them as open pages (status and run differ)
  Origin: T-57 restart fix, known gap in `docs/Review_T57.md` (Andreas, 2026-12-16: "yes" to the ticket). Found by reading the code, not seen on dev. Open: should a run group such pages at all, or stop at the limit? Needs grilling.
- [ ] T-122 Test coverage in general: work out which behaviour is tested at which level, and which gaps to close (needs grilling)
  Andreas 2026-12-16: "maybe add it to another ticket id like to work out test coverage in general" (from T-109). Related: T-119 (e2e in checks.sh), T-82 (runs side by side).
  Known gaps from T-108/T-109: no browser test with two sessions (warning for another upload), none for the "Upload n" rows; upload migration tested with made-up files only.

## Done
- [x] T-110 [status: accepted Andreas 85007b2 2026-12-16] [route: /implement-spec] Remove what is not started: "…" menu with "Entfernen" for files, folders, uploads (T-105, spec `docs/Remove_Files.md`) — done 2026-12-16 — on dev (source `85007b2`), accepted by Andreas
  Spec: T-105
  Instruction: "/implement-spec t110" (Andreas, 2026-12-16; scope: T-110 on branch `andreas-t110` in source and main repository, local only; end: reviewed)
  Question (Andreas): P2 (two new end-to-end tests, the spec says none) and P4 (broken-off files already go without a question), in `docs/Review_T110.md`
  Decided (Andreas, 2026-12-16, review P2, P4): "1 they can stay, 2 yes but they are not removed silently" (P2: the new end-to-end tests stay; P4: broken-off files go without a question, but not silently)
  Instruction: "merge and push" (Andreas, 2026-12-16; scope: source `0d98064..85007b2` into `andreas` and pushed to dev, main repository `andreas` merged locally; end: pushed)
  Next: in `andreas` (source `85007b2` pushed 2026-12-16, main repository `8bda32a` local); Andreas tries it on dev and accepts.
  Accepted: "110 ok" (Andreas, 2026-12-16, after the list of checks on dev).
- [x] T-109 [status: accepted Andreas c5c5f74 2026-12-16] [route: /implement-spec] The run choice dialog "Was soll die Verarbeitung tun?" on both pages (T-105, spec `docs/Remove_Files.md`) — done 2026-12-16 — on dev (source `0d98064`), accepted by Andreas
  Spec: T-105
  Question (Andreas): review P2 (new files offered while an upload runs) and P5 (what the upload page's button counts), in `docs/Review_T109.md`
  Decided (Andreas, 2026-12-15, review P2, P5): "1 ok, but give the option to queue it once finished, 2 yes" (P2: new files left out of the dialog during an upload, with the option to start them once it has finished; P5: the button counts all changes)
  Decided (Andreas, 2026-12-15): "direct start make it show a warning with 2 choices start directly or like wait for upload and queue it" ("Verarbeitung starten" while files are uploading)
  Follow-up built and reviewed. Next: as T-108. Question (Andreas): F10 in `docs/Review_T109.md` (uploads of other tabs or users in the warning).
  Decided (Andreas, 2026-12-15, F10 and the merge of `andreas-t105-slice1` into `andreas`): "1 yes, 2 wait" (warning also for uploads of other tabs or users, "Nach dem Upload starten" only for the own one; no merge for now)
  Instruction: "you can merge" (Andreas, 2026-12-16; scope: `andreas-t105-slice1` into `andreas`, both repositories; end: merged)
  Instruction: "merge and push" (Andreas, 2026-12-16; scope: T-108, T-109, source `1f9b03f..0d98064` into `andreas` and pushed to dev, main repository `andreas` local; end: pushed)
  Next: in `andreas` (source `0d98064` pushed, main repository `9fa10da` local); Andreas tries it on dev and accepts.
  Two-session browser test moved to T-122 (Andreas 2026-12-16).
  Accepted: "109 ok" (Andreas, 2026-12-16, after the list of criteria).
- [x] T-108 [status: accepted Andreas 0e0fbe1 2026-12-16] [route: /implement-spec] Uploads as their own rows: numbered uploads in "Ihre Uploads", existing files grouped once (T-105, spec `docs/Remove_Files.md`) — done 2026-12-16 — on dev (source `0d98064`), accepted by Andreas
  Spec: T-105
  Instruction: "/implement-spec T-108 T-109" (Andreas, 2026-12-15; scope: T-108, T-109 on integration branch `andreas-t105-slice1` in source and main repository, local only; end: both reviewed)
  Next: in `andreas`, pushed to dev with T-109 (source `0d98064`, 2026-12-16); Andreas tries it on dev and accepts.
  Accepted: "108 ok" (Andreas, 2026-12-16, after the list of criteria).
- [x] T-123 "Ihre Uploads": a collapsed row sums up the states of its files, e.g. "4 fertig · 3 Fehler · 5 abgebrochen" (needs grilling) — done 2026-12-16 — kept as idea I-4 instead of a ticket, linked from T-117 ("only add it as and idea", Andreas 2026-12-16); nothing built
  Andreas 2026-12-16: "id like the tree to show in collapsed state a summary like 4 done 3 error 5 canceled".
  Related: T-104 (group "Abgebrochen"), T-117 (grouping menu), T-111 ("wird entfernt"); pool finding in `docs/Findings_Pool.md`: groups show a dot, files a status badge.
- [x] T-56 [status: accepted Andreas 0c5966d 2026-12-15] [route: /implement-spec] Classification changes move borders (T-21, spec `docs/Grouping_and_Classification.md`) — done 2026-12-16 — accepted on dev by Andreas 2026-12-15; 0c5966d
  Instruction: "/implement-spec t56 t57 wait for T-92 review on their own integration branch" (Andreas, 2026-12-14; scope: T-56, T-57 on branch `andreas-t56-57` in source and main repository, local only; end: both reviewed)
  Decided (Andreas, 2026-12-14, review Q1–Q4, R1 in `docs/T-56_Review_Grilling.md`): "1 yes keep, 2 yes with the notice and the force apply button we already had in the prototype, 3 yes, 4 yes"
  Decided (Andreas, 2026-12-14, R2.1 in `docs/T-56_Review_Grilling.md`): "move with a notic" (a split on a page that became discard moves to the next page, with a notice).
  Decided (Andreas, 2026-12-14): "ok" — notice and action label computed at request time may rarely differ from the applied result; the click acts on the current state.
  Instruction: "wait for T-95 and merge both together" (Andreas, 2026-12-14; scope: once T-95 is reviewed, merge `andreas-t86-slice1` and `andreas-t56-57` into `andreas` in both repositories; push only after he sees the outgoing range; end: merged)
  Merged into `andreas` (source `66817af`, fast-forward, `scripts/checks.sh` green); source `andreas` pushed at `06c803d` with T-93 round 2 ("push", Andreas, 2026-12-14, via the T-89–T-95 session).
  Spec: T-21
  Acceptance finding (Andreas on dev, 2026-12-14): "i set a border before removed it and put it back and it was in the without doc folder, but the sequence should still hold" — fix on source `andreas-t56-accept`.
  Next: source `andreas` pushed at `0c5966d` with the acceptance fix ("push both", Andreas, 2026-12-14); he resets "Dokumente bilden" on dev, retests and accepts.
  Accepted (Andreas, 2026-12-15): "t56 ok".
- [x] T-57 [status: accepted Andreas 1f9b03f 2026-12-16] [route: /implement-spec] Resets remove documents, corrections stay (T-21, spec `docs/Grouping_and_Classification.md`; amended for ADR 0009) — done 2026-12-16 — accepted on dev by Andreas 2026-12-16; 1f9b03f
  Spec: T-21
  Acceptance finding (Andreas on dev, 2026-12-14): "files not ingested will keep the app running if a reset to docs of previous files is done" — diagnosis on source `andreas-t57-accept`.
  Finding resolved (2026-12-15): not a reset bug — 20 ocr_page jobs wait forever because the model answers not found (rule of 2026-11-23); follow-up T-106. "Änderungen anwenden" opens the run choice (source `c820dfb`, not merged).
  Follow-up of the finding is T-107 (was T-106, renumbered).
  Acceptance finding (Andreas on dev, 2026-12-15): "the reset cleared it however theres no restart button appearing now, but theres work which could be done, this is a bug" — after the Dokumente bilden reset: 0 documents, stage 4 0/593, "Verarbeitung abgeschlossen", no Verarbeitung starten.
  Finding fixed: pages without documents after a reset count as open pages (source `688da75`, `7327394`; review and checks in `docs/Review_T57.md`); on dev with `1f9b03f` ("merge and push that i can have a look at it", Andreas, 2026-12-16).
  Next: Andreas accepts on dev: after the Dokumente bilden reset "Offene Seiten bereit" shows Verarbeitung starten, the documents come back with the user borders, the run ends.
  Accepted (Andreas on dev, 2026-12-16): "2 ok, 3 ok, 4 ok, 5 ok", then "1 ok" (restart after the reset, documents back with the user borders, confirmation text, what the reset removes, run choice).
- [x] T-118 Border UI e2e suite rewritten for border pills and Entscheidung aufheben (T-93 follow-up) — done 2026-12-16 — border e2e suite matches the pill UI, merged into andreas (80b61c2), e2e 67/67
  Instruction: "rewrite the e2e" (Andreas, 2026-12-15; ends "skip e2e for now"; scope: the border UI e2e suite broken since group G and H; end: suite green).
  Suite rewritten (9efeced on andreas-border-e2e): 67/67 twice, desktop and phone; npm test 219, typecheck green. Open: menu wording while removal of a sure-border decision waits (A6/D2 accept both).
  2026-12-15 Andreas "leave it as is": waiting removal on a sure border shows the app's entry with ✦, no note; A6/D2 pinned (23c569d); full e2e 67/67. Source andreas moved to 0f0a81d (T-72): merge before a push.
- [x] T-72 Diagnose the flaky tests: grouping retry (`test_one_retry_recovers_grouping_with_a_distant_ingest_failure[assemble_document]`, older than T-53) and pool semaphore (`test_semaphore_heartbeat_keeps_the_slot`, T-54 retro) — ticket in `docs/Flaky_Grouping_Retry_Test.md` — done 2026-12-15 — ok
  Instruction: "then ill wait until finished to get it properly done" (Andreas, 2026-12-08; scope: T-72, T-78, T-79, T-80 wait until W-70 and T-67 are merged, then get their status markers and run through the guard, no override; end: T-67 merged)
  Diagnosed and fixed on `andreas-t72` (source `b68cc00`, local; diagnosis in the ticket document): one product bug (latest job after a clock step), the rest test races.
  Instruction: "yes, review and merge into andreas, no push" (Andreas, 2026-12-15; scope: T-72; end: merged)
  Added `test_a_slot_lost_during_the_call_is_taken_back` (T-56/T-57 session, via Andreas 2026-12-15) and six tests with the same margins: fixed on `andreas-t72`, source `ddffe20`, tests only.
  Next: first part merged into local `andreas` (source `0f0a81d`); Andreas decides on merging `ddffe20`, the push (deploys to dev) and closing.
  Instruction: "review fix merge and push" (Andreas, 2026-12-15; scope: T-72 `ddffe20`: merge into `andreas` in both repositories, push source `andreas`, deploys to dev; end: pushed)
  Instruction: "close t72 and clean up once it's pushed" (Andreas, 2026-12-15; scope: T-72; end: done)
  Outcome: listed tests diagnosed and fixed, product fix (latest job after a clock step), source `2e72cc7` pushed; not reproduced: upload-tree timeout, first-wait failure.
- [x] T-93 [status: reviewed docs/Review_T93.md 1f09fd9 2026-12-14] [route: /implement-spec] Page strip: split line, join in the row, user border, reset labels per kind (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-15 — Accepted 2026-12-15; border pills, ✦ menus; 4aea9ec
  Instruction: "yes go ahead" (Andreas, 2026-12-14; scope: /implement-spec T-89 to T-95 on integration branch `andreas-t86-slice1` in source and main repository, local only; end: T-95 reviewed)
  Sorted (Andreas 2026-12-14: "ok, continue"): 5 fix now, 11 keep, 3 wording confirmed, 3 pool, 1 to T-72; list in `docs/Review_T86_Slice1.md`.
  Merged into source `andreas` at `871485a` (fast-forward, "yes, fast-forward andreas, no push", Andreas, 2026-12-14); pushed for the deploy ("ja", Andreas, 2026-12-14), `scripts/checks.sh` green.
  T-93 acceptance findings (Andreas on dev 2026-12-14: join gone after a user split; join looked like a link) fixed and reviewed; source `andreas` at `ae67263`, pushed ("yes", Andreas, 2026-12-14), `scripts/checks.sh` green.
  T-90 acceptance finding (Andreas 2026-12-14: a long status pill runs past the card): fix `b810e3e`, pushed ("yes push the badge fix", Andreas, 2026-12-14; checks red only on the known flaky grouping test, T-72).
  T-93 round 2 (Andreas 2026-12-14: chip and join both go after a click; "Rückgängig" for a misclick): merged with T-56/T-57, reviewed; source `andreas` at `06c803d`, `scripts/checks.sh` green, pushed with T-56/T-57 ("push", Andreas, 2026-12-14).
  Accepted (Andreas, 2026-12-14): "t89 ok, t90 ok, t91 ok"; T-92: "otherwise t92 ok".
  T-93 acceptance round 3 (Andreas 2026-12-14): strip rows shifted by one gap width; fixed, source `andreas` at `4f946bc`, checks green, pushed ("yes", Andreas, 2026-12-14).
  Unsure border plaque with "Passt": fix now under T-93 (T-106 taken back, ADR-global-0032); grilled 2026-12-14, `docs/Unsure_Border_Plaque.md`.
  Next (T-93 to T-95): Andreas views them on dev and accepts.
  Spec: T-86
  Unsure border plaque built, reviewed twice, findings sorted ("yes"); source `andreas` at `ab64700` (local), checks green.
  Plaque: source `andreas` pushed at `ab64700` ("yes", Andreas, 2026-12-14).
  Instruction: "the whole ui is buggy around these features, i want every case tested before you present another solution to me" (Andreas, 2026-12-14; scope: border UI of T-93/T-94 and the plaque; end: T-93 accepted)
  Every border UI case tested (59 e2e, 1280/390); final review fixes; folding batches with 'n Grenzen prüfen'; andreas at 5119e50, checks green; awaiting push
  Source andreas pushed at 5119e50 ("ja", Andreas 2026-12-15); Next: Andreas accepts T-93 to T-95 on dev; open: confirmation after a rerun makes the border sure
  Decided (Andreas 2026-12-15): "getrennt wie gebaut" — a confirmed border that a rerun makes sure reads "Getrennt".
  Acceptance finding on dev (Andreas 2026-12-15, image): Zustand cell of a joined document with counts overflows the row under the next plaque; fix now, case F1 tested at 1280/1670/390.
  Decision 4 changed (Andreas 2026-12-15: "yes"): a join on an unsure border replaces the plaque by the join chip at once; fix now, case F2.
  F1 (Zustand cell) and F2 (join shown as the user's choice) fixed, 65 e2e, checks green; source andreas pushed at 2775b39 ("ok", Andreas 2026-12-15).
  Decided (Andreas 2026-12-15, "1 yes … 2 yes, 3 yes, 4 yes, yes but …"): border decisions live on the border as pills (waiting/applied, split/join; resolved unsure grey, user-only gold); Passt waits for apply; fix now, case group G, docs/Unsure_Border_Plaque.md.
  Instruction: "skip e2e for now" (Andreas, 2026-12-15; scope: group G rework, no e2e written/run, no screenshots; unit and backend tests only; end: until Andreas asks for e2e again or the session ends).
  Group G review sorted (Andreas 2026-12-15: "yes"): 9 fix now, 1 kept as built (a user split stops counting as changed once the app splits there too).
  Instruction: "push when ready" (Andreas, 2026-12-15; scope: group G with its review fixes, after checks.sh, without screenshots; end: that push).
  Andreas 2026-12-15: "yes" — the push of source andreas may carry 848ee0b (run-choice fix of the T-56/T-57 session).
  Group G with review fixes: checks green (244/290/214); source andreas pushed at a1362c4 with 848ee0b ("push when ready", Andreas 2026-12-15); e2e still broken by G (skip e2e).
  Finding (Andreas on dev 2026-12-15): "this pill is barely visible" — applied-join pill in the strip; fix now with stronger contrast, screenshots.
  Andreas 2026-12-15: "id like the vertical pills being written from bottom to top (180 deg rotation)"; and "no way back to the apps decision" → menu entry that removes the decision (H3, H4).
  2026-12-15: Andreas "ok": removing an applied Passt applies at once; "↺ Entscheidung aufheben" kept; pushed source andreas 4aea9ec (H1-H4, Stapel label; checks 244/293/219 green). Decisions in docs/Unsure_Border_Plaque.md.
- [x] T-94 [status: reviewed docs/Review_T94.md 13c5278 2026-12-14] [route: /implement-spec] Refusals that resolve: change and join (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-15 — Accepted 2026-12-15; change-and-join; 4aea9ec
  Blocked by: T-93
  Spec: T-86
