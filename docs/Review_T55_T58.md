# Code review: T-55 and T-58 (integration branch `andreas-t55-58`)

Date: 2026-12-08. Two axes, run separately (skill `code-review`).
Source: since `239a075` up to `757e287`. Project repository: since `f38ca7d` up to `fcee9ef`.
Spec: `docs/Grouping_and_Classification.md`, tickets T-55 and T-58.

## Standards

Hard violation:
1. N+1 queries (AGENTS.md, rule 8): `apply_border_changes` (`akt/service.py:801-823`) runs one query per changed
   page for its previous document and `ready_batch_stretches` (about 3 queries) per changed page. Set-based like
   `apply_classification_changes`.

Judgement calls:
2. Refusable join reasons kept twice: `JOIN_REFUSED` (`pipeline/decide_border.py:93`) and the keys of
   `JOIN_REFUSALS` (`api/main.py:246`); the shown refusal reads `border_rules["fixed"]` (`main.py:794`), the enforced
   one recomputes with `resolve_window` (`main.py:900ff`) — they can disagree.
3. Effective border written twice: `effective_border` (Python, `service.py:737`) and `_effective_border` (SQL,
   `:743`), both hard-coding `("open", "none")`.
4. `correct_border` repeats the shape of `correct_classification` (`service.py:697-773`); same for
   `change_page_border` and `change_page_classification` (`main.py:871`, `:900`).
5. `BorderControl` repeats the state handling of `ClassificationDot` (`frontend/app/verarbeitung/page.tsx:64-142`).
6. Border values as bare strings in the backend (the frontend has a `Border` type).
7. `__all__` in `akt/__init__.py:155-158` out of alphabetical order.
8. `counts_for` plus a delegating `document_counts` in `tools/golden/golden/compare.py:40,53` (acceptable: keeps
   existing callers).

Checked and fine: no AI material, ticket or ADR IDs in the source or its commit message; made-up test data; readme,
`Data_Model.md` and `Golden_Tests.md` consistent; migration `b81f3c5e2a47` with matching downgrade; no new tuning
numbers.

## Spec

Implemented but wrong:
1. T-58 measures the user's borders: "measured are the app's borders (the suggestion), never the user's". The export
   takes `suggested_document` from `PAGE.document_id`, which follows the effective border since T-55
   (`akt/service.py:848`, `app/tools/export_reference.py:62`). `docs/Golden_Tests.md` claims otherwise.
2. `docs/Golden_Tests.md` calls the folder-change input on "the default"; `folder_change_weight` is 0 in all configs
   and the code default, so both runs come out the same as configured.
3. T-55: "re-assembles the stretches whose effective border … changed" — `ready_batch_end` (`service.py:1357`, from
   `pipeline/ocr.py:51`) still filters on `Page.border_before`, ignoring applied user borders.

Missing or partial:
- `docs/Reference_Export.md:82,114`: "T-55 fills `document_key`"; it stays empty (`export_reference.py:57`).
- No backend test of a split or join across a folder change ("Allowed across … a folder change").

Not asked for (for Andreas to decide):
- A user border counts as sure and gets no unsure mark (`api/main.py:78-80`); documented in Data_Model v52.
- A return to "Vorschlag" also records `document_split`/`documents_joined` with `"suggestion": true`
  (`main.py:186`).

## Fixes

One fix pass, 2026-12-08: source `550b1a7`; project repository `d812fce` (T-55), `8eb00f4` (T-58).

Standards:
1. Fixed: `apply_border_changes` runs a fixed number of queries; one pure `_stretches_around` serves it and
   `ready_batch_stretches`; `_batch_bounds` reads several batches at once.
2. Fixed: `JOIN_REFUSALS` in `api/main.py` is the only list; `_join_refusal(page)` reads the stored
   `border_rules["fixed"]` for both the list and the PUT. Trade-off: until T-56 re-decides borders after a
   classification change, a refusal can follow a stale reason (recomputing on every list request was the
   alternative).
3. Fixed: only the SQL `_effective_border` remains, fixed borders named once (`_FIXED_BORDERS`).
4. Fixed in the service (`_set_correction`); the two API handlers stay apart (shared part interleaved with
   different checks; an extraction would need callbacks).
5. Fixed: `useCorrection<T>` hook shared by `ClassificationDot` and `BorderControl`.
6. Fixed: `akt.Border` StrEnum in the backend; the API keeps its string `Literal` (contract, matches the frontend).
7. Fixed: `__all__` sorted.
8. Left as is.

Spec:
1. Fixed: the export's `suggested_document` is the document as the app's borders form it (id of its first page);
   `document_key` holds `Page.document_id` (effective borders) — also closes the first "Missing" item. CSV columns
   unchanged; `tools/golden` reads only `suggested_document` (new test). Readme, `Reference_Dataset.md`,
   `Reference_Export.md` (amended 2026-12-08) and `Golden_Tests.md` updated.
2. Fixed: `Golden_Tests.md` says the weight is 0 everywhere and how to run "with" and "without".
3. Fixed: `ready_batch_end` follows the effective border.
- Missing test added: split and join across a folder change (API test with the job pool).
- "Not asked for": decided by Andreas 2026-12-14 ("user border becomes no uncertainty however a user mark, yes for
  the other"): a user border gets no unsure mark but the user mark (as built); a return to "Vorschlag" keeps recording
  its event with `"suggestion": true`. No code change.

Tests after the fixes: backend 455 passed, 1 skipped (`scripts/test.sh`); ruff clean; frontend `vitest` 64 passed,
`tsc` clean; `tools/golden` 33 passed. No AI material in the source or its commit messages.
