# T-105 grilling: remove files from "Ihre Uploads"

Status: answered and confirmed (Andreas, 2026-12-15: "yes, mark the grilling as confirmed"). Spec: `Remove_Files.md`.
Covers T-105, T-104 (group "Abgebrochen (n)") and the removal part of T-27 (Andreas, 2026-12-15: "grill T-105 together
with T-104 and T-27").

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

## Round 2

Questions (2026-12-15):
1. Batch or upload: the app records no upload; suggestion: keep "Noch nicht gestartet" and "Stapel n", both removable
   as a whole.
2. List before or after deleting: (a) a dialog with the list before, (b) a message after. Suggestion: a.
3. Selection: Ctrl/Cmd-click toggles, Shift-click selects a range, a plain click opens the row, "Auswählen" shows
   checkboxes, a folder or batch selects all in it, a bar at the bottom acts. Suggestion: yes, shared with T-97.
4. A marked file stays in place, greyed, "wird entfernt", with "Doch behalten"; it counts as one waiting change and
   the changes of its pages no longer count. Suggestion: yes.
5. While a run is going: (a) marking and applying always possible, applying drops the file's open jobs; (b) blocked.
   Suggestion: a; a file still uploading has no "Entfernen".
6. An emptied batch disappears, the others keep their numbers, its number is never used again. Suggestion: yes.
7. Corrections on removed pages: classifications go; a split moves to the next remaining page of the batch; a join
   lapses; borders between new neighbours are decided afresh; notice as in T-56. Suggestion: yes.
8. The same file uploaded again while marked: (a) the mark is taken back with a message, (b) refused. Suggestion: a.
9. Freed page limit: pages moving up are read at the next "Verarbeitung starten" as new work. Suggestion: yes.
10. History (T-99): (a) with file name, (b) number only, (c) not at all. Suggestion: a.

Answers (points 3 to 10 not answered yet, asked again in round 3):
- **R2.1a** upload and batch are different things, id like to remove an upload as a whole lets say i took a wrong folder in that should be easy
- **R2.1b** however removing a whole batch still should be possible but that includes some sort of warning mechanism for the user as some files already got processed, and this needs totally different handling like clearing all jobs of the batch showing what was already done and asking the user to continue or really delete it etc..
- **R2.2a** the behavior of this was already decided however without removing items, i can remeber it being like that if an ensemble of different tasks comes together (removing, altering, new upload as batch) the user gets a small dialog which actions he wants to take with a selection menu

Looked up for R2.2a: the run choice dialog (`docs/Retry_and_Run_Choice.md`, T-71): one checkbox per kind of work that
exists (new work, failures, waiting changes), all ticked, "Ausführen" and "Abbrechen"; with one kind only the button
acts at once. Since source `c820dfb` (T-57) "Änderungen anwenden" opens it too, on the processing page only.

## Round 3

Questions (2026-12-15):
1. An upload becomes an object of its own (everything dropped or chosen in one go). Shown (a) only in "Noch nicht
   gestartet", (b) also inside a batch that holds more than one upload. Suggestion: b.
2. An upload not started goes at once after a confirmation; a whole batch at once after its warning; an upload, folder
   or file inside a started batch is marked and goes with "Änderungen anwenden". Suggestion: yes.
3. The batch warning shows files, pages, pages read, documents and corrections, with "Behalten" and "Endgültig
   löschen"; meanwhile (a) processing goes on, (b) the batch is paused. Suggestion: a.
4. The run choice dialog gets "n Dateien endgültig löschen" with the list: ticked at first, unticked files stay marked;
   opens for removals alone too; opens on the upload page too; order: delete, other changes, new files. Suggestion: yes.
5. to 12.: points 3 to 10 of round 2 again, with the same suggestions.

Answers (points 4 to 12 not answered yet, asked again in round 4):
- **R3.1a** 1 b
- **R3.1b** this also gives the batch toggle a different meaning, maybe it should be a view switch where the user can select grouping like upload batched documents documenttypes etc
- **R3.2a** 2 yes
- **R3.3a** 3 b this will also need the support of restarting a paused batch
- **R3.3b** with this functionality the system can maybe even support start and resume of runs in general, note that as idea which needs grilling especially around enlarging batches if paused and more is uploaded

R3.3b is noted as idea I-3 (`ideas/I-3-pause-and-resume-runs.md`).

## Round 4

Questions (2026-12-15):
1. A menu "Gruppieren nach" replaces the switch "Nach Stapel", each page with its own choices, remembered: "Ihre
   Uploads": Stapel (default), Upload, Ordner; "Dokumente": Stapel (default), Ohne Gruppierung, later Dokumentart
   (after T-24). Suggestion: yes.
2. The menu (a) is its own ticket in the same spec, after removal, (b) is built with it. Suggestion: a.
3. "Entfernen" on a running batch pauses it: no waiting job starts, running ones finish and keep their results;
   "Behalten" resumes, "Endgültig löschen" clears; with the browser closed it stays "angehalten" with "Fortsetzen" and
   "Entfernen"; with nothing running only the warning appears. Suggestion: yes.
4. A paused batch is woken (a) only by "Fortsetzen" or "Behalten"; the other actions skip it and its changes keep
   waiting; (b) by any of them. Suggestion: a.
5. Files uploaded while a batch is paused form the next batch, until I-3 is grilled. Suggestion: yes.
6. The open suggestions: a) dialog (round 3, 4), b) selecting (round 2, 3), c) marked files (2, 4), d) during a run
   (2, 5), e) emptied batch, number never reused (2, 6), f) corrections (2, 7), g) same file again (2, 8), h) freed
   page limit (2, 9), i) history with file name (2, 10). Suggestion: yes to all.

Answers:
- **R4.1a** 1 yes
- **R4.2a** 2 yes
- **R4.3a** 3 yes
- **R4.4a** 4 a
- **R4.5a** 5 yes
- **R4.6a** 6 e) if reusing batch numbers is save id lean towards that
- **R4.6b** i) make the green bar showing the limit start getting grey to see which pages are in and how many were processed

Read as: R4.2a: its own ticket (a). R4.6: the other suggestions of point 6 are accepted as written.

Looked up for R4.6a (source `848ee0b`): the number is stored only on FILE and DOCUMENT; jobs and events do not carry
it. So using the number of a removed newest batch again is safe. The number of a removed older batch stays free: the
numbers give the Akt order, so a new batch must come last.

Confirmed for R4.6b (Andreas, 2026-12-15): "6i was additional to your suggestion": the history shows removals with the
file name, and the limit bar is an extra.

Looked up after round 4: one drop or choice is one request to the api, so it can be recorded as one upload. FILE.
pages_before gives both the Akt order and the page limit; after a removal it leaves gaps, which grouping reads as a
batch not complete, and a new batch could get places already taken. The spec must settle this.

## Round 5

Questions (2026-12-15):
1. The limit bar, full width = planned pages: grey uploaded and not read, green read (read pages of deleted files
   included); text "412 von 1.000 Seiten · 390 gelesen", "davon 12 aus gelöschten Dateien"; warnings move to the label
   and the notice; bar and numbers stop at the planned pages, so the margin stays silent; own small ticket.
   Suggestion: yes.
2. An upload's name: "<folder> · 15.12., 14:32 · 152 Dateien", without a folder "Upload · …". Suggestion: yes.
3. A continued file belongs (a) to its original upload, (b) to a second one. Suggestion: a.
4. Files from before are grouped into uploads once, by their upload time. Suggestion: yes.
5. Pages moved between batches (T-96): deleting a batch or file deletes its pages wherever they are and rebuilds the
   other documents right away; foreign pages moved into it return to their original place; the warning names both;
   whichever of T-96 and this work comes second builds it. Suggestion: yes.

Answers:
- **R5.1a** 1 we agreed on pages already read and removed later still counting towards the plans page limit, this should be visible, you can also split between uploaded and processed as well, keep my point in mind otherwise your suggestions sound good
- **R5.2a** 2 maybe number them as upload n - foldername if present - datetime - filecount
- **R5.3a** 3 a
- **R5.4a** 4 yes
- **R5.5a** 5 yes

Read as: R5.1a: the bar has three parts: read, read and removed (still counted), uploaded and not read. R5.2a: "Upload
3 · Genehmigungen · 15.12., 14:32 · 152 Dateien"; an upload's number follows the rule of batch numbers (R4.6a).

## Answer trace

| Point | Andreas's words | Landed in | Spec sentence |
|---|---|---|---|
| R1.1a | yes, but make the änderungen andwenden then notice the user that [list] is deleted | spec: Applying | The dialog "Was soll die Verarbeitung tun?" gets one more choice, "n Dateien endgültig löschen", with up to ten file names and "+ n weitere", ticked at first; unticked files stay marked. |
| R1.2a | c however a batch is everything not yet started, so maybe its better to call it upload if you meant that | spec: What can be removed, and when | Files, folders, uploads, "Noch nicht gestartet" and whole batches can be removed in one step. |
| R1.2b | also id like the selection tools with shift and ctrl again to delete a section of files | spec: Selecting | Ctrl/Cmd-click toggles a row, Shift-click selects the visible rows from the last one, a plain click opens the row. |
| R1.3a | a and c | spec: Selecting | Each row has a "…" menu with "Entfernen" or "Doch behalten", reachable with the keyboard. |
| R1.4a | 4b | spec: Page limit | Unread pages are freed, and storage always goes down. |
| R1.5a | all except clearing out old uploads | spec: Broken-off uploads | A new upload no longer clears broken-off files; they stay until the user removes or continues them. |
| R1.6a | yes | spec: Out of Scope | Removing single pages: a page set to irrelevant is out of processing and can be brought back. |
| R2.1a | upload and batch are different things, id like to remove an upload as a whole lets say i took a wrong folder in that should be easy | spec: Uploads | An upload is recorded as an object of its own: project, number, who, when. |
| R2.1b | however removing a whole batch still should be possible but that includes some sort of warning mechanism for the user as some files already got processed, and this needs totally different handling like clearing all jobs of the batch showing what was already done and asking the user to continue or really delete it etc.. | spec: Removing a batch | The warning names files, pages, pages read, documents and the user's corrections, with "Behalten" and "Endgültig löschen". |
| R2.2a | the behavior of this was already decided however without removing items, i can remeber it being like that if an ensemble of different tasks comes together (removing, altering, new upload as batch) the user gets a small dialog which actions he wants to take with a selection menu | spec: Applying | The dialog also opens when removals are the only kind of work, and it opens on the upload page as well. |
| R3.1a | 1 b | spec: Uploads | Upload rows stand inside "Noch nicht gestartet", and inside a batch that holds more than one upload. |
| R3.1b | this also gives the batch toggle a different meaning, maybe it should be a view switch where the user can select grouping like upload batched documents documenttypes etc | spec: Grouping menu (own ticket) | A menu "Gruppieren nach" replaces the switch "Nach Stapel": "Ihre Uploads" offers Stapel, Upload and Ordner, "Dokumente" offers Stapel and Ohne Gruppierung; Stapel is the default. |
| R3.2a | 2 yes | spec: What can be removed, and when | Files, folders and uploads in a started batch are marked and deleted on "Änderungen anwenden"; a whole batch is deleted at once after its warning. |
| R3.3a | 3 b this will also need the support of restarting a paused batch | spec: Removing a batch | "Entfernen" on a batch with open work pauses it at once, then shows the warning; without open work only the warning appears. |
| R3.3b | with this functionality the system can maybe even support start and resume of runs in general, note that as idea which needs grilling especially around enlarging batches if paused and more is uploaded | spec: Out of Scope | Pausing and resuming runs in general, and enlarging a paused batch with files uploaded meanwhile, are idea I-3 and need their own grilling. |
| R4.1a | 1 yes | spec: Grouping menu (own ticket) | "Dokumentart" follows once document types exist (T-24). |
| R4.2a | 2 yes | spec: Further Notes | the grouping menu and the limit bar are separate tickets. |
| R4.3a | 3 yes | spec: Removing a batch | The batch shows "angehalten" with "Fortsetzen" and "Entfernen". |
| R4.4a | 4 a | spec: Removing a batch | Only "Fortsetzen" and "Behalten" resume a batch; "Verarbeitung starten", retries and "Änderungen anwenden" skip it, and its changes keep waiting. |
| R4.5a | 5 yes | spec: Removing a batch | Files that become ready while a batch is paused form the next batch, as today. |
| R4.6a | 6 e) if reusing batch numbers is save id lean towards that | spec: Uploads | the next number is the highest one in use plus one, so the number of a removed newest batch is used again and that of an older one stays free. |
| R4.6b | i) make the green bar showing the limit start getting grey to see which pages are in and how many were processed | spec: Limit bar | The bar shows three parts in this order: read, read and removed, uploaded and not read; its full width is the planned pages. |
| R5.1a | 1 we agreed on pages already read and removed later still counting towards the plans page limit, this should be visible, you can also split between uploaded and processed as well, keep my point in mind otherwise your suggestions sound good | spec: Page limit | Pages read and later removed stay counted: the project keeps their number, and the pages that may be read are the first ones in Akt order up to the limit less this number. |
| R5.2a | 2 maybe number them as upload n - foldername if present - datetime - filecount | spec: Uploads | It is named "Upload n · folder · date, time · n Dateien"; without one common top folder the folder is left out. |
| R5.3a | 3 a | spec: Uploads | A continued file stays in its original upload; new files of the same request form a new one. |
| R5.4a | 4 yes | spec: Uploads | Existing files are grouped once, by project and upload time, in the migration. |
| R5.5a | 5 yes | spec: Moved pages (T-96) | A page is deleted with its file, also when it lies in a document of another batch; that document is rebuilt with the removal. |
