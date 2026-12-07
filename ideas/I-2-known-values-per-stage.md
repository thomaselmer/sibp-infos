# I-2: Known values per stage, grown through the application's own corrections

- **Status:** open, to be grilled with Andreas before anything changes
- **Raised by:** Andreas, 2026-11-26, after the golden recording run on dev (T-33) and a look at T-34
- **Related:** T-34 (golden tests, `docs/Golden_Tests.md`), T-21 to T-25 (`docs/Grouping_and_Classification.md`),
  `Architecture.md` section 11 (measured stage by stage)

## Idea
The golden dataset has one goal (Andreas): known values for known input, so a run can say whether each job computed
its result right; where it differs, the job responsible is tweaked. Nothing else.

A fully labelled dataset is the same work the application is meant to save, so no labelling machinery is built
for it. Instead:
- **Only what is known counts:** the folder structure (documents, types) and `types.csv`; the rest is reported, not
  counted.
- **The known part grows through the application's own correction actions** (change page classification, move a
  page, split or join documents, change the type), recorded as events anyway; for the golden project they are
  exported as the expected output of the stage they correct.
- **Per stage, one vertical slice:** the job, its view and correction actions, corrections as known values, the
  benchmark comparing that stage (on correct input from the stage before), then tweaking the job. Start with
  `ocr_page` (classification), then grouping, `find_sections`, `classify_document`.

## Decided (Andreas, 2026-12-03, T-45)
- **Way of building:** each step is built completely, including its UI and correction actions, tested on its own at
  the seam of its task and expected outcome; only then the next step.
- **Comparison:** the golden project is processed in the dev app; a database dump in `ds_snapshots` is compared
  locally against the golden folders and `ds_labels/types.csv` (starting values confirmed). No separate stack.
- **Corrections stay** (never overwritten by a rerun or reset). Andreas prefers that they influence the weights of a
  model rather than piling up as stored events and data; how they are kept is open (below). **Learning from
  corrections is left out for now** ("ok for now keep the learning out", Andreas, 2026-12-03).
- **Golden tooling outside the product source** ("for me side tools are fine, even the labeling machinery, i dont
  want that stuff to be part of the p82b source", Andreas, 2026-12-03): comparison, labels, reports and the like
  may exist as side tools, but not in the source submodule; where they live is open.
- **Coarse direction** (Andreas, 2026-12-03): build UI features for the actions a user can take in the app; the T-34
  golden work stays as it is for now; what stays in the source and what moves out is decided when it is due.
- **Also in the slices:** reorder pages, and duplicates (in the concept the system decides and the user undoes, D02).
- **No own stack for the golden run** (Andreas, 2026-12-07): the golden project runs in the dev application itself
  (T-45); T-42's own stack is dropped and its workflow and script are removed under T-34.

## Decided (Andreas, 2026-12-07, T-59 grilling round 1)
- **One reference format, two sources:** the golden dataset's truth comes from its folder structure through a
  converter (side tool); a project's corrections come from an export of the application. Both give a reference
  dataset in one format; comparison reads only that format and the application's export, never the share layout or
  the database. Label files, proposals and approval by renaming are dropped.
- **Side tools live in this repository, outside the source submodule** (a folder of their own with its own Python
  project); they import nothing from the application.
- **A correction is kept as one current row per corrected object and kind:** the application's suggestion at that
  moment, the user's choice, the model or version that made the suggestion, who and when. A later correction of the
  same object replaces the row; no event history.
- **Corrections survive a rerun and a reset;** they are removed only with their object. This reverses T-51's
  behaviour and the rerun note in `docs/Data_Model.md`; Thomas confirms it against D02 before prod.
- **User corrections are captured now; using them for tuning is configurable** and off until Thomas (and legal
  advice) have answered; the instruction "ok for now keep the learning out" stays.
- **Side-tool tasks carry the marker `[side-tool]`;** a spec whose user stories all have the developer as actor is a
  side tool.

## Decided (Andreas, 2026-12-07, T-59 grilling round 2)
- **Tuning with user corrections needs two switches:** the environment allows it (`config/<env>.yaml`) and the
  project agrees (a flag per project); both off by default, prod off until Thomas has answered.
- **Export:** an admin command in the application writes one project's state as a reference dataset (per page the
  application's result, the correction if any, the model or version; no user names); it refuses when a switch is
  off. Its format is described in this repository's docs. Pages are identified as in round 3.
- **Recording and replaying model answers stays in the product** as test infrastructure; its folder becomes a setting
  of its own instead of `${P82B_GOLDEN_DATASET_DIR}/ds_recordings`; `golden_order_similarity_threshold` goes.
- **Two tasks:** T-60 `[side-tool]` removal and move (takes T-34 and T-45), T-61 corrections as data and the export
  (after T-60; `/to-spec` and `/to-tickets` for T-61 only).

## Decided (Andreas, 2026-12-07, T-59 grilling round 3)
- **Pages in the export keep the application's page identity;** the tuning loop reruns the same project (corrections
  survive). Exact hash matching stays only in the golden converter (share file to uploaded file); matching similar
  but different images waits for the duplicate checks (T-25).
- **Golden reference = the converter's output with the golden project's corrections on top;** where both speak, the
  correction wins. **What is measured is always the suggestion,** never the corrected value. The label files of T-34
  are not needed: per-page truth is corrected in the application (none were written on the share; `types.csv` stays).
- **Split of T-34:** to `tools/`: compare, measures, the converter parts of the share reader (type mapping, file
  filtering, hash matching). Out of the source: label files, proposals and approval (T-38), order proposals and
  checks (T-39), snapshots (T-40, replaced by the export), findings table (T-41), the golden browser test,
  `config/e2e-golden.yaml`, `docker-compose.golden.yaml`, workflow and script (T-42); `docs/Error_Catalogue.md` goes,
  the rule "every error found becomes a test first" stays. Page order is compared again with T-55 and T-56.

## Open points
- How corrections adjust weights (learning) is left out for now; kept as rows, they can serve it later.
- The correction actions are part of Thomas's concept; their workflow, and corrections surviving reruns and resets,
  need his confirmation (D02).
- Whether user corrections may be used for tuning at all: Thomas and legal advice (questionnaire to follow).
- Reorganising T-21 to T-25 into slices with a correction part (done for T-21, tickets T-52 to T-58).
