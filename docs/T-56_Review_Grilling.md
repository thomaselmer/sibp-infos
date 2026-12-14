# T-56 review grilling: lapsed user borders and the notice

Status: answered (Andreas, 2026-12-14). Spec: `docs/Grouping_and_Classification.md`, "Spec: slice Dokumente bilden
(T-21)". Source: the final code review of T-56 (`docs/Review_T56.md`), which found the spec saying both "lapses" and
"is removed" for a user border on a page that became `discard`, and a kept user join overriding a border that a later
classification change made fixed.

Each point below gives the question as asked, with its suggestion, and then Andreas's answer verbatim. "yes" accepts
the suggestion. The verbatim answers are also in the T-56 entry of `TASKS.md`.

## Round 1

Questions (2026-12-14):
1. A user border before a page that became `discard`: keep the correction row (no effect while the page is
   irrelevant, applies again once it is reclassified) or delete it? Suggestion: keep it.
2. A kept user join whose spot a later classification change makes a fixed border (a `process`/`keep` change).
   Suggestion: the fixed border wins, the join lapses as in 1, and the same notice names it.
3. The same at a batch start (every page before the joined page became `discard`). Suggestion: as in 2.
4. The notice: name the kind ("Ihre Trennung …", "Ihre Zusammenführung …") and the reason (irrelevant, fixed
   border), computed when the request arrives. Suggestion: yes.

Answers:
- **R1.1a** (lapsed border on a discard page) yes keep
- **R1.2a** (join at a new process/keep border) yes with the notice and the force apply button we already had in the prototype
- **R1.3a** (join at a new batch start) yes
- **R1.4a** (notice kind, reason, timing) yes

"The force apply button we already had in the prototype" is the T-86 prototype's resolving action of a refused join,
"n X zu Y ändern und zusammenführen" (`docs/T-86_Redesign_Spec.md`, "Join refusal"; built in T-94).

## Round 2

Raised by Andreas on the draft scenarios (2026-12-14): a split before a cover sheet that became irrelevant lapsed,
and the app would then join the two documents again, though they stay two documents. Question: what happens to a
user split whose page became `discard`? Suggestion: it moves to the next page of the batch that is not `discard`
(unless that page has a user border of its own), the correction stays on its page, no notice; a join still lapses
with a notice. Alternative: lapse with a notice as answered in R1.1a.

Answer:
- **R2.1a** (split on a page that became discard) move with a notic

Read as: the split moves as suggested, and a notice says where it moved.

## Answer trace

| Point | Andreas's words | Landed in | Spec sentence |
|---|---|---|---|
| R1.1a | yes keep | spec: Implementation Decisions | A user border on a page that became `discard` keeps its correction, which applies on its page again once the page is no longer `discard` (amended 2026-12-14, Andreas, T-56 review; was: removed). |
| R2.1a | move with a notic | spec: Implementation Decisions | A user split on such a page moves to the next page of the batch that is not `discard`, unless that page has a user border of its own, and a notice says where it moved; a user join on such a page lapses with a notice. |
| R1.2a | yes with the notice and the force apply button we already had in the prototype | spec: Implementation Decisions | A user join whose spot became a `process`/`keep` change lapses the same way, and its notice offers the resolving action of a refused join ("n X zu Y ändern und zusammenführen"). |
| R1.3a | yes | spec: Implementation Decisions | A user join whose spot became a batch start lapses the same way, without an action. |
| R1.4a | yes | spec: Implementation Decisions | The notice names the kind ("Ihre Trennung", "Ihre Zusammenführung") and the reason (irrelevant page, fixed border), and is computed when the request arrives. |
