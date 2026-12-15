# T-105: Remove files, uploads and batches

Grilling sources: `Remove_Files_Grilling.md`

Spec for T-105. Covers T-104 (group "Abgebrochen (n)") and the removal part of T-27. Terms: `GLOSSARY.md` (upload,
batch, paused batch, removal, waiting change, apply changes). Written against source `andreas` at `848ee0b` and the
border rules of `Data_Model.md` at `8ab9502`.

## Problem Statement

A user who uploads the wrong files cannot get rid of them. A wrong folder stays in "Ihre Uploads", is read and costs
pages of the plan, and its pages form documents that do not belong to the Akt. Uploads that broke off stay as rows
"Upload abgebrochen" until the next upload clears them silently, also those the user still wanted. The app does not
know what was uploaded together, so the list cannot show the wrong folder as one thing. And the bar of the page limit
shows only how much was uploaded, not how much of it was read.

## Solution

The user can remove files, folders, whole uploads and whole batches in "Ihre Uploads", from a menu on the row or for a
selection. What was not started goes at once after a short confirmation. What lies in a started batch is marked "wird
entfernt", can be kept after all, and is deleted with "Änderungen anwenden", which lists the files first. A whole batch
is paused, the user sees what was already done, and either keeps it or deletes it for good.

Every drop or choice becomes a numbered upload with a row of its own. Broken-off uploads sit in a group "Abgebrochen
(n)" until the user removes or continues them. The bar of the page limit shows pages read, pages read and removed
(still counted) and pages uploaded but not read. A menu "Gruppieren nach" replaces the switch "Nach Stapel".

## User Stories

Uploads
1. As a user, I want everything I drop or choose in one go shown as one upload, so that I recognise what I did.
2. As a user, I want an upload named with its number, folder, time and file count, so that I spot a wrong folder.
3. As a user, I want an upload without a folder named without one, so that the name is never misleading.
4. As a user, I want to see the uploads inside a batch that holds several, so that I can still remove one as a whole.
5. As a user, I want files I continue after a break to stay in their upload, so that the folder stays together.
6. As a user, I want my earlier files grouped into uploads too, so that the list looks the same for all of them.

Removing what is not started
7. As a user, I want to remove a file not started, so that it is never read.
8. As a user, I want to remove a folder or an upload not started in one step, so that a wrong folder is easy to undo.
9. As a user, I want to remove everything in "Noch nicht gestartet", so that I can begin again.
10. As a user, I want a short confirmation with the number of files and pages, so that I do not delete by a slip.
11. As a user, I want to remove a file that could not be read at once, so that the error does not stay.
12. As a user, I want storage and unread pages freed, so that I can upload the right files.

Broken-off uploads
13. As a user, I want broken-off files in a group "Abgebrochen (n)" at the top, so that I see what did not arrive.
14. As a user, I want the group only while it holds files, so that the list stays quiet.
15. As a user, I want to remove one of them or all without a confirmation, since nothing complete is lost.
16. As a user, I want a hint that choosing the files again continues the upload, so that I know my way on.
17. As a user, I want them to stay when I upload something else, so that nothing vanishes silently.

Removing from a started batch
18. As a user, I want files, folders and uploads of a started batch marked, not deleted, so that I can think again.
19. As a user, I want a marked file greyed with "wird entfernt" in its place, so that I see what will go.
20. As a user, I want "Doch behalten" on a marked file or selection, so that I can take it back.
21. As a user, I want a marked file counted as one waiting change, so that the count stays true.
22. As a user, I want to mark and apply while processing runs, so that I need not wait for a run I do not want.
23. As a user, I want choosing a marked file again to keep it, so that the app does what I evidently want.

Applying
24. As a user, I want the dialog to list the files that will be deleted, so that I know before it is final.
25. As a user, I want the removals as a choice of their own, ticked at first, so that I can apply only the rest.
26. As a user, I want the dialog also when only removals wait, so that nothing final happens at one click.
27. As a user, I want the same dialog on the upload page, so that I learn one rule.
28. As a user, I want the affected documents built again, so that they hold only what belongs to them.
29. As a user, I want a message how many files were deleted, so that I know it is done.

My corrections
30. As a user, I want my split to move to the next page when its page goes, so that the documents stay apart.
31. As a user, I want to be told when a split moved or a join lapsed, so that nothing changes silently.
32. As a user, I want corrections on other pages untouched, so that my work stays.

Batches
33. As a user, I want to remove a whole batch, so that a wrong run leaves nothing behind.
34. As a user, I want the batch paused as soon as I ask to remove it, so that it costs nothing more while I think.
35. As a user, I want to see files, pages, pages read, documents and my corrections that would be lost, so that I decide
    knowingly.
36. As a user, I want "Behalten" to continue the batch where it stopped, so that asking costs nothing.
37. As a user, I want a batch left paused to say so, with "Fortsetzen", so that I can go on after closing the browser.
38. As a user, I want other actions to leave a paused batch alone, so that it does not start again by accident.
39. As a user, I want files I upload meanwhile in the next batch, so that the paused one stays as it is.

Selecting
40. As a user, I want to toggle rows with Ctrl or Cmd and select a range with Shift, so that I remove a section at once.
41. As a user, I want a plain click to open a row as before, so that nothing I know changes.
42. As a user, I want "Auswählen" with checkboxes, so that I can select on a phone or with the keyboard.
43. As a user, I want a folder, upload or batch to select everything in it, so that I need not open it.
44. As a user, I want a bar with the number selected, "Entfernen" and "Auswahl aufheben", so that I act on them.

Limit, grouping, history
45. As a user, I want to see in the bar what was read, what was read and removed, and what was only uploaded.
46. As a user, I want pages that move up within the limit read at my next start, so that nothing runs unasked.
47. As a user, I want to choose what each list is grouped by, and find my choice again, so that I see it my way.
48. As a user, I want removals in the history with file name, pages and time, so that I know later why a document
    changed.

## Implementation Decisions

### What can be removed, and when
- Files, folders, uploads, "Noch nicht gestartet" and whole batches can be removed in one step.
- Files not started, and started files that could not be read and have no pages, are deleted at once after a short
  confirmation naming the number of files and pages.
- Files, folders and uploads in a started batch are marked and deleted on "Änderungen anwenden"; a whole batch is
  deleted at once after its warning.
- A file still uploading has no "Entfernen"; "Abbrechen" of the running upload covers it.
- A selection may mix these: one confirmation says how many files go at once and how many are marked. A selection that
  covers a whole batch is treated as the removal of that batch. If only marking happens, nothing is asked.
- An upload of which some files are started and others not is removed by the row it is shown in: the row's files only.
- Deleting is final; there is no soft delete (`Data_Model.md`).

### Uploads
- An upload is recorded as an object of its own: project, number, who, when. Every file belongs to one. One request of
  the browser (one drop or choice) is one upload; a request of which no new file is accepted makes none.
- It is named "Upload n · folder · date, time · n Dateien"; without one common top folder the folder is left out.
- A continued file stays in its original upload; new files of the same request form a new one.
- Upload rows stand inside "Noch nicht gestartet", and inside a batch that holds more than one upload.
- Existing files are grouped once, by project and upload time, in the migration.
- An upload without files left is deleted. The numbers of uploads and batches follow one rule: the next number is the
  highest one in use plus one, so the number of a removed newest batch is used again and that of an older one stays free.

### Broken-off uploads
- "Abgebrochen (n)" stands at the top of "Ihre Uploads" while there are broken-off files, with "Entfernen" per row and
  "Alle entfernen", without a confirmation, and a hint that choosing the same files again continues them.
- A new upload no longer clears broken-off files; they stay until the user removes or continues them.
- They do not count towards the storage, as before.

### Marking
- A marked file stays in its place, greyed, with the status "wird entfernt" and "Doch behalten".
- It counts as one waiting change; other waiting changes of its pages do not count while it is marked.
- The mark survives a stage reset. Processing of a marked file goes on until the removal is applied.
- Choosing a marked file again (same path and size) takes the mark back; nothing is sent, and a message says so. Once
  deleted, the file counts as new and its pages are read and counted again.

### Applying
- The dialog "Was soll die Verarbeitung tun?" gets one more choice, "n Dateien endgültig löschen", with up to ten file
  names and "+ n weitere", ticked at first; unticked files stay marked.
- The dialog also opens when removals are the only kind of work, and it opens on the upload page as well.
- While files are uploading, the dialog does not offer the new files for now, so that the upload stays one batch; it
  offers to start their processing once the upload has finished (amended 2026-12-15).
- "Verarbeitung starten" with only new files waiting warns while files are uploading, with two choices: start now with
  the files already there, or start once the upload has finished (amended 2026-12-15).
- The warning also appears while another tab or user uploads to the project; starting after the upload is offered only
  for the upload of this tab (amended 2026-12-15).
- "Änderungen anwenden" counts all waiting changes on both pages, borders included (amended 2026-12-15).
- The order is: removals, other changes, then the run. Removals and changes are one "apply changes" event that says
  which of both it holds, with the ids of the files the user confirmed; a file marked after the dialog opened is not
  deleted. An event without this means changes only (the old behaviour).
- After it, a message says how many files were deleted; moved splits and lapsed joins use the notice of T-56.

### Deleting and rebuilding
- The engine of the project deletes, in the transaction of the event, as a stage reset does. Files not started have no
  jobs; the api deletes them directly.
- Deleting a file deletes its pages with everything on them, and every job with one of these objects as a target; open
  jobs leave their lanes, and a result still arriving is ignored. Token usage stays.
- **The gap is closed.** The later files' "pages before" and the later pages' sequences move up in the same
  transaction, under a lock shared with "Verarbeitung starten". So a batch stays without gaps, as grouping expects, a
  new batch never takes places in use, and unread pages move up within the limit. The order does not change.
- Documents that held a removed page, and those on both sides of it, are taken apart. Borders whose window held a
  removed page are decided again; then the stretches around them are assembled. If the first page of a batch went, the
  next one becomes the batch start. Documents of other batches are not touched.
- The stored original, page images, turned images and previews go as well. This happens after the commit, and not
  before the last running job of the file has ended or lost its lease; what fails is kept on record and tried again.

### Corrections of removed pages
- Corrections go with their page, except a split: it moves to the next remaining page of its batch, unless that page
  has a user border of its own; the rule for irrelevant pages (T-56) applies from there.
- A user join lapses when its page or the page before it is removed, since the two pages it joined are no longer both
  there. Joins lapse before splits move.
- A user split or "Passt" on a remaining page stays.

### Removing a batch
- "Entfernen" on a batch with open work pauses it at once, then shows the warning; without open work only the warning
  appears.
- The warning names files, pages, pages read, documents and the user's corrections, with "Behalten" and "Endgültig
  löschen".
- While a batch is paused none of its waiting jobs starts; jobs already in their lanes but not begun go back to
  waiting without counting as an attempt; jobs already running finish and their results are kept, and follow-up jobs
  wait.
- The pause is stored, so it survives a reload and a restart of the engine. The batch shows "angehalten" with
  "Fortsetzen" and "Entfernen".
- Only "Fortsetzen" and "Behalten" resume a batch; "Verarbeitung starten", retries and "Änderungen anwenden" skip it,
  and its changes keep waiting.
- The counts that offer work (new files, open pages, failures, waiting changes of the bar) leave paused batches out. A
  project with only paused work does not show "läuft".
- Files that become ready while a batch is paused form the next batch, as today.

### Moved pages (T-96)
- A page is deleted with its file, also when it lies in a document of another batch; that document is rebuilt with the
  removal. Pages of other batches moved into a removed one return to their original place. The warning names both.
- Whichever of T-96 and this spec is built second builds this.

### Page limit
- Pages read and later removed stay counted: the project keeps their number, and the pages that may be read are the
  first ones in Akt order up to the limit less this number. Unread pages are freed, and storage always goes down.
- "Read" means the page has a reading when it is removed.
- Pages that move up within the limit are new work for the next "Verarbeitung starten"; nothing starts by itself.

### Limit bar
- The bar shows three parts in this order: read, read and removed, uploaded and not read; its full width is the planned
  pages.
- The text reads "412 von 1.000 Seiten · 390 gelesen, davon 12 aus gelöschten Dateien"; the last part only when there
  are any.
- Nearing or passing the limit is told by the label and the notice; the bar keeps its colours. The three parts differ
  by more than colour.
- The api caps all numbers at the planned pages, so the silent margin is never shown.

### Selecting
- Ctrl/Cmd-click toggles a row, Shift-click selects the visible rows from the last one, a plain click opens the row.
- "Auswählen" shows checkboxes; a folder, upload or batch selects everything in it and shows when only part is selected.
- The bar at the bottom centre shows "n Dateien", "Entfernen", "Doch behalten" when marked files are selected, and
  "Auswahl aufheben". Escape clears the selection.
- Each row has a "…" menu with "Entfernen" or "Doch behalten", reachable with the keyboard.
- The selection logic is shared with the page selection of T-97; only the meaning of a plain click differs.

### Grouping menu (own ticket)
- A menu "Gruppieren nach" replaces the switch "Nach Stapel": "Ihre Uploads" offers Stapel, Upload and Ordner,
  "Dokumente" offers Stapel and Ohne Gruppierung; Stapel is the default.
- Each page keeps its own choice in the browser; the stored switch is taken over ("off" becomes Ordner and Ohne
  Gruppierung). With Upload, each upload is one group whatever its batches, its files with the batch tag.
- "Dokumentart" follows once document types exist (T-24).

### History
- Each removal is an event with file names, number of files and pages, and the batch or upload when it went as a whole.
- The history panel (T-99) shows it with file name, pages and time, without undo. Whichever is built second adds it.

### Data model and api
- New: the upload, with a number unique in the project; the file's upload; the file's removal mark; the project's count
  of pages read and removed; the paused batches; the stored objects still to be deleted. `Data_Model.md` gets them, and
  "Remove file" and "Remove batch", in the tickets that build them.
- The api gets: preview of a removal (files at once, files to mark, pages, and for a batch what would be lost), remove,
  keep, pause and resume of a batch; "apply changes" takes the choice. The server decides which way each file goes; the
  page only shows it. A removal whose files changed in the meantime is refused with the reason and does nothing.

## Testing Decisions

- A good test acts as the user or the browser does and checks what is shown, answered, queued and stored; it does not
  look at component internals or at how a query is built.
- **Backend seam: the HTTP api, with the engine run in the test** against the test services, as the tests of border
  corrections, the run choice, batches and uploads do. Covered: each way of removing and what remains; the closed gap
  and the rebuilt documents; splits that move and joins that lapse; removal during a run with a late result; pause,
  resume and an engine restart; the actions that skip a paused batch; the page limit; numbers used again; continued
  and marked files; objects gone from the store, also after a failed first try; the migration of existing files.
- **Frontend seam: the two pages**, with Vitest, Testing Library and the mocked api, extending their page tests.
  Covered: menu, selection with mouse, keyboard and checkboxes, confirmation, marks, the dialog on both pages, the
  batch warning, the paused batch, the group "Abgebrochen", upload rows, the limit bar and the grouping menu.
- No new seam and no new end-to-end test; Andreas reviews on dev.
- Made-up data only.

## Out of Scope

- Removing single pages: a page set to irrelevant is out of processing and can be brought back.
- Pausing and resuming runs in general, and enlarging a paused batch with files uploaded meanwhile, are idea I-3 and
  need their own grilling.
- Previews of files before processing (T-27), paging and search (T-26).
- Undoing a removal, and a bin.
- Grouping by document type (T-24).

## Further Notes

- For Thomas before prod: pages read and removed stay counted towards the limit; the removal workflow.
- The order of building is settled when the tickets are cut. Uploads and removing what is not started bring the user's
  main case (a wrong folder) first; the grouping menu and the limit bar are separate tickets.
- T-95 ("Nach Stapel") is replaced by the grouping menu; until then the switch stays as it is.

## Andreas's scenarios

- I take a wrong folder in: 152 files. In "Noch nicht gestartet" I see "Upload 3 · Genehmigungen · 15.12., 14:32 · 152
  Dateien", choose "Entfernen", confirm, and it is gone; the storage and the free pages are as before.
- I notice the wrong folder only after "Verarbeitung starten", and the batch also holds a good upload. I mark the
  upload, and "Änderungen anwenden" shows me the list of files that will be deleted. After it the documents of the good
  upload are complete and hold no page of the wrong one, and the bar still counts the pages that were already read.
- A batch is running and I want to remove it. It pauses and I see what was already done. I close the browser; later the
  batch says "angehalten", I press "Fortsetzen", and it finishes as if nothing had happened.
- I split before the first page of a file and later remove that file. The documents before and after it stay apart, and
  a notice says where my split is now.

Owned by: T-105

## Tickets

Cut 2026-12-15 (Andreas: "yes"). Each ticket is tested at the seams in "Testing Decisions"; all test data made up.
After T-108, T-117 can run beside T-110; after T-111, T-112, T-113 and T-116 can run in parallel. Each ticket brings
`Data_Model.md` in step with what it builds.

### T-108: Uploads as their own rows

**What to build:** every drop or choice is recorded as a numbered upload and shown as a row "Upload n · folder · date,
time · n Dateien" in "Noch nicht gestartet" and in a batch that holds more than one upload. See "Uploads".

**Blocked by:** none.

- [ ] One request of the browser is one upload; a request of which no new file is accepted makes none.
- [ ] The name holds the one common top folder, or none; number, time and file count are right.
- [ ] A continued file stays in its original upload; new files of the same request form a new one.
- [ ] A batch with one upload shows no upload row; one with several shows each with its folders and files.
- [ ] The migration groups existing files once by project and upload time; every file has an upload afterwards.
- [ ] With the switch "Nach Stapel" off the list looks as before.

### T-109: The run choice dialog on both pages

**What to build:** "Änderungen anwenden" on the upload page opens "Was soll die Verarbeitung tun?" when other work waits
too, exactly as on the processing page. One dialog for both pages; no new kind of work yet. See "Applying".

**Blocked by:** none.

- [ ] Both pages offer the same kinds of work, all ticked, and do the same for each choice.
- [ ] With one kind of work only, both pages act at once, as today.
- [ ] The notices of lapsed and moved borders, errors and the waiting button behave the same on both pages.
- [ ] The processing page behaves as before.
- [ ] While files are uploading, new files are offered only for the time after the upload (amended 2026-12-15).
- [ ] "Verarbeitung starten" during an upload warns and offers to start now or after the upload (amended 2026-12-15).
- [ ] An upload of another tab or user brings the warning too, without the choice to start after it (amended 2026-12-15).
- [ ] The button counts all waiting changes on both pages, as the dialog does (amended 2026-12-15).

### T-110: Remove what is not started

**What to build:** a "…" menu on each row with "Entfernen" for files, folders, uploads and "Noch nicht gestartet"; after
a short confirmation they are gone, with their stored files. See "What can be removed, and when" and "Deleting and
rebuilding".

**Blocked by:** T-108.

- [ ] The confirmation names the number of files and pages; "Abbrechen" changes nothing.
- [ ] Rows, storage and counted pages go down at once; the upload goes with its last file.
- [ ] The number of a removed newest upload is used again, that of an older one stays free.
- [ ] A file still uploading has no "Entfernen".
- [ ] The stored originals are gone; a failed deletion is kept on record and tried again.
- [ ] A removal whose files were started in the meantime is refused with the reason and deletes nothing.
- [ ] The removal is recorded as an event with file names, files and pages.
- [ ] The menu works with the keyboard and on a phone.

### T-104: Group "Abgebrochen (n)"

**What to build:** broken-off files stand in a group at the top of "Ihre Uploads" until the user removes or continues
them. See "Broken-off uploads".

**Blocked by:** T-110.

- [ ] The group shows only while it holds files, with their number and the hint on continuing.
- [ ] "Entfernen" per row and "Alle entfernen" act without a confirmation and delete what reached the store.
- [ ] A new upload leaves the group as it is; choosing the same files again continues them in their upload.
- [ ] Broken-off files do not count towards the storage and are not started.

### T-111: Remove from a started batch

**What to build:** files, folders and uploads of a started batch are marked "wird entfernt", can be kept after all, and
are deleted with "Änderungen anwenden" after the dialog listed them; the documents around them are built again. See
"Marking", "Applying", "Deleting and rebuilding" and "Page limit".

**Blocked by:** T-109, T-110.

- [ ] A marked file stays greyed in its place, counts as one waiting change, and survives a stage reset.
- [ ] The dialog lists up to ten names and "+ n weitere", ticked; unticked files stay marked; it opens for removals
      alone, on both pages.
- [ ] Only the files the dialog listed are deleted; removals come before other changes, these before the run.
- [ ] An "apply changes" event without the new details means changes only.
- [ ] Afterwards the batch has no gap: later pages moved up in the same order, the next batch takes no place in use.
- [ ] Documents around the removed pages are built again; other documents stay as they are.
- [ ] Removing the first page of a batch makes the next one the batch start; an emptied batch disappears.
- [ ] During a run the file's open jobs go, a late result is ignored, and nothing of the file is left in the store.
- [ ] Pages read stay counted; unread pages free the limit; pages that move up are read at the next start only.
- [ ] A started file that could not be read and has no pages goes at once after a confirmation.
- [ ] Choosing a marked file again keeps it, sends nothing and says so; a deleted one counts as new.

### T-112: Corrections when pages go

**What to build:** the user's splits and joins around removed pages keep their sense, and a notice says what changed.
See "Corrections of removed pages".

**Blocked by:** T-111.

- [ ] A split on a removed page moves to the next remaining page of the batch, unless that has a user border.
- [ ] A join lapses when its page or the page before it goes; joins lapse before splits move.
- [ ] A split with no page left behind it lapses.
- [ ] The notice names moved splits and lapsed joins with the reason that the page was removed.
- [ ] Splits and "Passt" on remaining pages stay, applied or waiting.

### T-113: Remove a whole batch

**What to build:** "Entfernen" on a batch shows what would be lost and deletes the batch at once on "Endgültig löschen".
See "Removing a batch" (the pause follows in T-114).

**Blocked by:** T-111.

- [ ] The warning names files, pages, pages read, documents and the user's corrections.
- [ ] "Behalten" changes nothing; "Endgültig löschen" removes files, pages, documents, jobs and stored objects.
- [ ] Other batches keep their documents and numbers; their pages move up within the limit.
- [ ] The number of a removed newest batch is used again, that of an older one stays free.
- [ ] The event names the batch.

### T-114: Pause and resume a batch

**What to build:** "Entfernen" on a batch with open work pauses it at once; it goes on with "Behalten" or "Fortsetzen",
also after the browser was closed. See "Removing a batch".

**Blocked by:** T-113.

- [ ] After the pause no waiting job of the batch starts; running ones finish, their results are kept, and follow-ups
      wait.
- [ ] Jobs taken back from their lanes lose no attempt; jobs of other batches run on.
- [ ] The batch shows "angehalten" with "Fortsetzen" and "Entfernen"; this survives a reload and an engine restart.
- [ ] "Verarbeitung starten", retries and "Änderungen anwenden" skip it; its changes keep waiting and do not count in
      the bar.
- [ ] A project with only paused work does not show "läuft".
- [ ] Files that become ready meanwhile form the next batch.
- [ ] A batch without open work only shows the warning.

### T-115: Select several rows

**What to build:** rows are selected with Ctrl/Cmd, Shift or checkboxes, and a bar at the bottom removes or keeps them.
See "Selecting".

**Blocked by:** T-113.

- [ ] Ctrl/Cmd-click toggles, Shift-click selects the visible rows from the last one, a plain click opens the row.
- [ ] "Auswählen" shows checkboxes, usable with the keyboard and on a phone.
- [ ] A folder, upload or batch selects everything in it and shows when only part is selected.
- [ ] The bar shows the number of files and the actions that fit; Escape and "Auswahl aufheben" clear it.
- [ ] One confirmation says how many files go at once and how many are marked; only marking asks nothing.
- [ ] A selection that covers a whole batch gets the warning of the batch.
- [ ] The selection logic can be used by the page selection of T-97.

### T-116: Limit bar in three parts

**What to build:** the bar shows pages read, read and removed, and uploaded but not read. See "Limit bar".

**Blocked by:** T-111.

- [ ] Three parts in this order over the planned pages, told apart by more than colour, in light and dark.
- [ ] The text names pages, pages read and, when there are any, those of deleted files.
- [ ] Nearing or passing the limit shows in the label and the notice; the bar keeps its colours.
- [ ] No number or part goes beyond the planned pages, also in the answer of the api.

### T-117: "Gruppieren nach" menu

**What to build:** a menu in place of the switch "Nach Stapel" on both pages. See "Grouping menu".

**Blocked by:** T-108.

- [ ] "Ihre Uploads": Stapel, Upload, Ordner; "Dokumente": Stapel, Ohne Gruppierung; Stapel is the default.
- [ ] Each page remembers its own choice; the stored switch is taken over.
- [ ] With Upload each upload is one group whatever its batches, its files with the batch tag.
- [ ] Ordner and Ohne Gruppierung look as the switched-off view does today.
