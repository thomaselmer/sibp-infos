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

## Open points
- How corrections are kept so that they survive a reset, serve as known values and adjust weights, without a growing
  pile of events (Suggestion in chat, 2026-12-03: one current row per corrected object instead of an event history).
- Andreas's concern: the repository should not grow around creating the test dataset; that is not paragraph82b's
  goal. To weigh against Codex's T-34 work (proposals and approval, order proposals, findings, snapshots) once
  Andreas has looked at it.
- The correction actions are part of Thomas's concept; their workflow needs his confirmation.
- Reorganising T-21 to T-25 into slices with a correction part, and shrinking T-34 to "compare against known values".
