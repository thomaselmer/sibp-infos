# Completed tasks — paragraph82b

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
- [x] T-43 Upload page, seen during the golden upload on dev (Andreas, 2026-11-26): list stays old until the upload ends; two redundant select buttons; refused and skipped files shown nowhere; failed jobs cannot be retried (moved to T-71); full text in `docs/TASKS_Details.md` — done 2026-12-15 — ok
  Decided: "yes close T-43" (Andreas, 2026-12-15): items 1-3 covered by T-89 and T-90, item 4 by T-71.
- [x] T-95 [status: reviewed docs/Review_T95.md dd32e20 2026-12-14] [route: /implement-spec] "Nach Stapel" switch on both pages (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-15 — accepted on dev by Andreas ("i accept t95", 2026-12-15)
  Spec: T-86
- [x] T-106 Model unavailable: show the waiting, fail "model not found" after max_attempts (needs grilling; changes the fallback rule of 2026-11-23) — done 2026-12-15 — not done: ID reused, entry moved to T-107
  Decided (Andreas, 2026-12-15): "id like c but not today, model is under decision" — C = visible state "Modell nicht erreichbar" plus "not found" counted and failed after max_attempts.
  Origin: dev 2026-12-14, 20 ocr_page jobs put back forever (model gpt-5-mini answers not found, no fallback); run shows "läuft". Model for ocr_page is under decision (Andreas).
- [x] T-92 [status: reviewed docs/Review_T92.md df45b65 2026-12-14] [route: /implement-spec] "Dokumente" list: batch bands, unsure edge, Beilagen folded, "Ohne Dokument" row (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-14 — accepted on dev by Andreas
  Spec: T-86
- [x] T-91 [status: reviewed docs/Review_T91.md d7c19cc 2026-12-14] [route: /implement-spec] Stepper with four stages, "Dokumente bilden" in the status API, one reset menu (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-14 — accepted on dev by Andreas
  Spec: T-86
- [x] T-90 [status: reviewed docs/Review_T90.md 9132518 2026-12-14] [route: /implement-spec] "Ihre Uploads" tree on the upload page, growing during the upload; toggle leaves the processing page (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-14 — accepted on dev by Andreas
  Spec: T-86
- [x] T-89 [status: reviewed docs/Review_T89.md 05ec9f7 2026-12-14] [route: /implement-spec] Upload card: one "Auswählen", progress, one-line thumbnails with "+ n", refused files (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-14 — accepted on dev by Andreas
  Spec: T-86
- [x] T-103 Tracker copy in `tools/tracker` from ai-workspace e3ace04: the spawn guard reads `TASKS.md` in every worktree (T-90 was refused while T-89 was `reviewed` only on `andreas-t86-slice1`) — done 2026-12-14 — copy at ai-workspace e3ace04; rule in docs/agents/issue-tracker.md
  Andreas, 2026-12-14: "yes add it, merge and update paragraph copy".
- [x] T-102 Tracker copy in `tools/tracker` from ai-workspace 9f7accf (no skipped status step, diagnosis passes the gate, grilling records check) — done 2026-12-14 — copy at ai-workspace 9f7accf, 410 tests pass, checker clean; rules in docs/agents/issue-tracker.md
  Andreas, 2026-12-14: "install it now".
- [x] T-10 Uploads survive interruptions: clear progress, warning before leaving, continue by name and size without duplicates, clean up abandoned uploads — done 2026-12-14 — tested on dev by Andreas, works: interrupted uploads shown at once (source c2f0ffb, c99b8cf on andreas)
  Made faster on Andreas's wish, reviewed, merged into `andreas` and pushed 2026-12-07 (`dd2f5bc`; a restore in `6ae6b1d` had put back "not merged"); tested on dev ("yes", Andreas, 2026-12-14).
- [x] T-88 [status: accepted Andreas 2026-12-14] [route: /implement] Look and shell of both pages: tokens, system font, dots with symbols, sticky action bar, message stack, states (T-86, spec `docs/T-86_Redesign_Spec.md`) — done 2026-12-14 — on dev, accepted ("i accept them")
  Decided (Andreas, 2026-12-14, on the open points 1–7): "1 ok, 2 ok, 3 ok, 4 navy in darkmode, the other is white with maybe navy accents, 5 explain, 6 ok, 7 shared hook" (7: one hook for loading with retry).
  Decided (Andreas, 2026-12-14): "5 yes, 4 dark mode yes, light mode how did the mockup handle it?" (5: keep the class checks; 4: brand navy sidebar in dark mode).
  Light-mode sidebar stays navy ("then leave light mode as is", Andreas, 2026-12-14). Merged into source `andreas` at `21dbc57` (fast-forward, "yes", Andreas, 2026-12-14); pushed for dev ("push it that i can view it on dev", Andreas, 2026-12-14), `scripts/checks.sh` green.
  Spec: T-86
- [x] T-101 Logo as in the "paragraph82b" mockup artifact: navy "§" box with gold check badge, "82b" in gold (T-86) — done 2026-12-14 — mockup logo on dev, accepted ("i accept them")
  Decided (Andreas, 2026-12-14): "b" (switch to the artifact's logo instead of keeping the built one); for Thomas: branding change before prod.
  Source branch `andreas-t101` at `c9af9a9`; review (standards, spec): no findings beyond judgement calls (19 px word size kept as in the mockup).
  Merged into source `andreas` (fast-forward) and pushed `andreas` ("yes", Andreas, 2026-12-14), `scripts/checks.sh` green.
- [x] T-86 UI redesign of the upload page and the "Dokumente" view (skill `apple-design`) — done 2026-12-14 — spec and tickets cut: docs/T-86_Redesign_Spec.md (grilled, ticketed), T-88 to T-100
  [spec: ticketed — grilled (docs/T-86_Grilling.md, Andreas 2026-12-14)]
  Instruction: "upload and documents for now" (Andreas, 2026-12-14; scope: upload page and documents view; end: none stated)
  Grilling rounds 1–15 answered (Andreas, 2026-12-14; verbatim in `docs/T-86_Grilling.md`); spec `docs/T-86_Redesign_Spec.md` (grilled). Slice 1 redesign, slice 2 moves and history with undo; takes T-43 items 1–3.
  For Thomas: system font instead of Inter from Google Fonts (GDPR); the new design and slice 2's concept before prod.
  Tickets T-88 to T-100 cut (Andreas, "yes to all", 2026-12-14); the ADR 0009 wording waits for Andreas and Thomas (T-96).
  Retro (2026-12-14): flow skills typed by Andreas ("ill type them"); lookup line in `AGENTS.md` skill flow; W-105 stale submodule and main-checkout warnings; guard: Andreas ("ill deal with it", W-98); prototype visual check: canvas pages rendered locally (stand-in runtime, Playwright).
- [x] T-87 Copy the tracker from ai-workspace W-99 into `tools/tracker/` (`task.py close` clears closed IDs from `Blocked by`) — done 2026-12-14 — copy at ai-workspace 5589a1c, compare.py clean, tests pass; no feature
- [x] T-55 [status: accepted Andreas 757e287 2026-12-14] [route: /implement-spec] Split and join with "Vorschlag", user borders as correction rows (T-21, spec `docs/Grouping_and_Classification.md`) — done 2026-12-14 — accepted by Andreas after his dev test; source 550b1a7; no feature
  Instruction: "/implement-spec t55 t58" (Andreas, 2026-12-08; scope: T-55 and T-58 on integration branch `andreas-t55-58` in both repositories; end: both tickets done)
  Instruction: "merge and push, i try it on dev" (Andreas, 2026-12-08; scope: merge `andreas-t55-58` into `andreas` in both repositories and push; acceptance after his dev test; end: pushed)
  Found 2026-12-14: that push never left (source `origin/andreas` still `239a075`). Instruction: "push t55 and t58 to dev" (Andreas, 2026-12-14; scope: push `andreas` in both repositories after `scripts/checks.sh`; end: pushed)
  Decided (Andreas, 2026-12-14; review "Not asked for"): "user border becomes no uncertainty however a user mark, yes for the other" — both as built, no code change.
- [x] T-85 Copy the tracker from ai-workspace W-97 into `tools/tracker/` (hook finds `guard.py` from the repository it was installed for, not the cwd: source submodule, other repo, no repo; passes when none is found); Andreas reruns the install — done 2026-12-14 — reinstalled by Andreas; no feature
  Andreas 2026-12-14: "i accept w97, ok". Copied at ai-workspace `aec06f9` (brings W-87, W-89, W-96 too); `compare.py` clean, copy's tests pass.
  Its checker wants the reviewed commit: T-55 `757e287`, T-58 `fcee9ef` added (Andreas 2026-12-14: "yes"). Next: Andreas merges `andreas-t85`, runs `python3 tools/tracker/install.py .` in the main checkout.
- [x] T-67 Task tracker checks and guards, standalone (ADR-paragraph-82b-0010) — done 2026-12-08 — checker, pre-commit, status gate, spawn and merge guards vendored into `tools/tracker/`; rules in `AGENTS.md` and `docs/agents/issue-tracker.md`; tracker terms in `GLOSSARY.md`
  Spec: `docs/Tracker_Takeover.md` (grilled with Andreas 2026-12-07/08, decisions 1–11)
  Scope: vendor the checker into `tools/` with `SOURCE.md`; pre-commit hook; status gate (`[status: ...]` replaces `[ready-for-agent]`, spec header status); spawn and merge guards
  Scope: claim/close/parent rules in `AGENTS.md` and `docs/agents/issue-tracker.md`; migrate tickets T-52 to T-66 and their specs (no status header yet) and the lines over 300 characters
  Decision: "paragraph should take over everythin" (Andreas, 2026-12-07 13:49; scope: all tracker checks, status gate and guards; end: none stated)
  Instruction: "ok" (Andreas, 2026-12-08; scope: T-83: T-78 to T-80 plain tasks, T-62 to T-64 spec status lines stay as history, T-83's extra migration choices accepted; end: T-67 done)
  Instruction: "1 2 however i like override as the tickets state, 3 ok" (Andreas, 2026-12-08; scope: merge andreas-t67 into andreas and push; tracker terms into GLOSSARY.md, "override" kept; Andreas runs the install himself; end: T-67 done)
- [x] T-84 [status: ready] Rules text and README entry (T-67, spec `docs/Tracker_Takeover.md`) — done 2026-12-08 — tracker rules in `AGENTS.md` and `docs/agents/issue-tracker.md`, install command in the README
- [x] T-83 [status: ready] Tracker copy and task-list migration (T-67, spec `docs/Tracker_Takeover.md`) — done 2026-12-08 — tracker copied into `tools/tracker/`, tasks migrated, offered install checked on a temporary clone
  Verified: offered install on a temporary clone with a worktree (files git-ignored, clone stays clean, Codex /hooks step printed); pre-commit in the worktree refused a stale `Blocked by`, passed a clean commit (2026-12-08)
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
- [x] T-34 Golden tests with labels and approved results — done 2026-12-07 — golden-only source tooling removed and replaced by T-60 side tools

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

- [x] T-48 Classification dot on each page, read only — done 2026-12-07 — classification and reading state on previews (submodule `af60544`)

- [x] T-47 Explorer tree for the pages on the processing page — done 2026-12-06 — batches, folders and lazy page previews with live state (submodule `c474622`)

- [x] T-33 Golden dataset on dev, read with the real models and recorded — done 2026-11-26 — all pages read (11 failed on NUL, fixed in `91ce5c4` and read again from the recordings), 574 OCR and 493 embedding answers in `ds_recordings` on the share, 3.24 M tokens (1.8% wasted); share writable for `alpsoft` (`/etc/fstab`); spark back to live

- [x] T-36 Reading the golden dataset share — done 2026-11-26 — type mapping, file filtering, hash matching and recording destination guard; merge into `andreas` open after the recording run (submodule integration branch `andreas-golden-dataset-reader`).

- [x] T-35 Robustness of engine, orchestrator and worker — done 2026-11-26 — design review findings, job graph, token meter (used/wasted, played-back answers count none), `ds_recordings`; two review rounds each; pushed and deployed (submodule `3f7b1ff`; Architecture and data model v44)

- [x] T-20 Slice 1: page embeddings and title features — done 2026-11-25 — implemented, two review rounds fixed, merged into `andreas` (submodule `8066360`, not pushed)

- [x] T-31 Catch-up and undo for embeddings — done 2026-11-25 — start run catches up, re-read clears and re-queues, resets tested (submodule `32078b8`)

- [x] T-30 `embed_page` after reading — done 2026-11-25 — vector columns, job type, progress stage (submodule `c6dc4d8`)

- [x] T-29 Embedding call in the model layer — done 2026-11-25 — shared fallback/slot rules, fake, recordings, `embed` config (submodule `1a7d559`)

- [x] T-28 Title features on every page — done 2026-11-25 — all 11 read and stored (submodule `3fe960a`)

- [x] T-19 Upload redesign — done 2026-11-25 — folders dropped or picked keep their paths, batch per "Verarbeitung starten" ordered by path, `PAGE.sequence` 1000 apart, tier limit in Akt order, already uploaded by path and size (submodule `ab9ef97`, review fixes `edcc865`: batch at the press, hidden folders left out, `FILE.pages_before`; Architecture v42, data model v43); upload into a document moved to T-22
- [x] T-11 Reach the dev environment directly — done 2026-11-25 — Caddy in front of frontend, api and Garage on the dev host, deployed from `andreas` for now (Architecture v35); the deploy switches to `dev` with T-9
- [x] T-13 Page previews — done 2026-11-25 — WebP previews at ingest and for turned pages, one-off command for older pages, browser cache with the image version in the links, content types (submodule `572030b`, `2855bcf`; Architecture v40); run the command on dev after the next deploy
