# T-105 grilling: remove files from "Ihre Uploads"

Status: in progress. Covers T-105, T-104 (group "Abgebrochen (n)") and the removal part of T-27 (Andreas, 2026-12-15:
"grill T-105 together with T-104 and T-27"). Spec: not written yet.

Settled before (`docs/Data_Model.md`): no soft delete, deleting is final after a confirmation; user changes are
collected and processed on "Apply changes"; removing a file removes its pages and rebuilds the affected documents.

Source today (`andreas` at `2775b39`): only broken-off uploads are ever removed, silently by the next upload
(`remove_abandoned_uploads`), and they do not count towards storage. A batch number is the highest one plus one, so
the number of an emptied newest batch would be used again. The page limit follows `FILE.pages_before`, set at the start.

Each point gives the question with its suggestion, then Andreas's answer verbatim. "yes" accepts the suggestion.

## Round 1

Questions (2026-12-15):
1. When does a removal take effect? (a) not in a batch yet, or unreadable without pages: at once after a confirmation;
   with pages: marked "wird entfernt", can be taken back, deleted on "Änderungen anwenden"; (b) always at once, only
   the rebuild waits. Suggestion: a.
2. What can be removed in one step? (a) single files; (b) files and folders; (c) files, folders and whole batches,
   including everything in "Noch nicht gestartet". Suggestion: c.
3. Where does the action sit? (a) a "…" menu on each row; (b) a bin icon; (c) a selection mode with checkboxes and one
   button. Suggestion: a.
4. Do removed pages free the page limit? (a) all; (b) only pages never read; (c) none. Suggestion: b, Thomas confirms
   before prod.
5. Group "Abgebrochen (n)": at the top and only when not empty; "Entfernen" per row and "Alle entfernen", without a
   confirmation; a hint that selecting the files again continues; the next upload still clears the rest. Suggestion:
   all four.
6. Removing a single page is out of scope ("discard" covers it). Suggestion: yes.

Answers:
- **R1.1a** yes, but make the änderungen andwenden then notice the user that [list] is deleted
- **R1.2a** c however a batch is everything not yet started, so maybe its better to call it upload if you meant that
- **R1.2b** also id like the selection tools with shift and ctrl again to delete a section of files
- **R1.3a** a and c
- **R1.4a** 4b
- **R1.5a** all except clearing out old uploads
- **R1.6a** yes

Read as: R1.5a: broken-off uploads stay in the group until the user removes or continues them; an upload no longer
clears them.
