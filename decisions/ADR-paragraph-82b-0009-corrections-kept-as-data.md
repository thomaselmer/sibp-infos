# ADR-paragraph-82b-0009: Corrections are kept as data and survive reruns and resets

- **Status:** Proposed
- **Date:** 2026-12-07
- **Decided by:** —

## Context
Users correct what processing suggests, e.g. a page's classification (T-46 to T-51). Andreas wants to tune
processing against known correct results: run, correct by hand, keep the corrected state as a reference dataset,
change the processing and measure whether its suggestions reach that state without user input; later possibly with
the corrections of real users. So far a reset of reading clears corrections (T-51) and a rerun deletes what people
entered (`docs/Data_Model.md`), while the concept says human corrections are never overwritten (D02). A correction
that is not kept when it is made cannot be recovered later. Worked out with Andreas on 2026-12-07 (T-59, decisions
in I-2).

## Decision
- A correction is kept as one current row per corrected object and kind (page classification now; borders and order
  later): the suggestion at that moment, the user's choice, the model or version that made the suggestion, who and
  when. A later correction of the same object replaces the row.
- Corrections survive a rerun and a reset; they are removed only with their object (file or page).
- Processing quality is always measured on the suggestion, never on the corrected value.
- An admin command exports one project's state as a reference dataset: per page, identified by the application's
  page identity, the suggestion, the correction if any, and the model or version; no user names.
- Using a project's corrections for tuning needs two switches, both off by default: the environment allows it
  (`config/<env>.yaml`) and the project agrees (a flag per project). Prod stays off until Thomas (and legal advice)
  have answered. Learning weights from corrections stays out for now.

## Alternatives considered
- Clear corrections on a reset or rerun (as built in T-51): simple, but loses the user's work against D02 and leaves
  nothing to tune against.
- An event history of every correction: complete, but grows without bound and is not needed to know the correct
  state.
- Labels kept as files outside the application (T-34): a second way of correcting the same things, and only for the
  golden dataset.

## Consequences
- The data model gets a correction row per object and kind; T-51's behaviour and the rerun note in
  `docs/Data_Model.md` are reversed (T-61).
- After a rerun, the application shows the user's choice where a correction exists and the new suggestion is kept
  beside it.
- The reference dataset format is described in this repository's docs; side tools read only that format.
- Thomas confirms the behaviour against D02 before prod.
