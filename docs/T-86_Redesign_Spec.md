# T-86: Redesign of the upload page and the "Dokumente" view

Status: ticketed — grilled (docs/T-86_Grilling.md, Andreas 2026-12-14)

Spec for T-86. Decisions with Andreas's verbatim answers: `docs/T-86_Grilling.md` (rounds 1–15 and the prototype
feedback). Prototype (throwaway, made-up data): private design canvas "T-86 prototype: Upload und Dokumente",
https://claude.ai/artifact/Q3eTPFLVbMjXzJXAKTH9Sh, version `1797250032-d092`. Written against the source branch
`andreas` (split, join, "Ohne Dokument" and waiting changes exist only there). Takes T-43 items 1–3.

Two slices. **Slice 1** is the redesign of what is built. **Slice 2** adds moves (one or several pages) and the
history with undo; Thomas confirms slice 2's concept before prod.

## Problem Statement

A user who uploads an Akt and checks how it was split into documents finds two pages that are hard to follow:

- The upload page lists files in a table that stays old while an upload runs; there are two select buttons; files
  the app refused or left out are shown nowhere.
- The processing page puts everything on one card: stage rows, a toggle between "Upload" and "Dokumente" over one
  tree, the development reset under each stage. Where the pages came from and which documents they formed are mixed.
- The look is dated, feedback feels dead (nothing moves, nothing confirms), colours carry no dark variants and the
  classification dot is colour only, and the pages are hard to use on a phone.
- A page in the wrong document can only be fixed by splitting and joining around it; a page from elsewhere cannot be
  brought in at all, and nothing can be undone except by setting each change back to "Vorschlag" one by one.

## Solution

**Slice 1.** The upload page becomes the place of the files: one drop zone with one "Auswählen" button, a progress
area with thumbnails that arrive as files do, a result line naming refused files, and the "Ihre Uploads" tree
(batch › folder › file › pages with their classification dots), which grows while the upload runs. The processing
page becomes the place of the run and its result: a stepper with four stage bullets joined by progress bars, one line
of counts, "Verarbeitung starten", and the "Dokumente" list as its main content, with split and join done directly in
the page strip. Both pages share the unchanged sidebar, a sticky action bar ("Änderungen anwenden" and the waiting
count) and one place for messages. A switch "Nach Stapel" shows the lists by batch or across batches. Every refusal
the user can resolve offers one button that resolves it and does the action.

**Slice 2.** Pages can be dragged, or sent with "Verschieben nach …", into any document of the project, one or
several at once; the app places them by their page numbers where it can and marks what needs a look. A history
sidebar lists every change, newest first, and any step can be undone, together with the later steps built on it.

## User Stories

Slice 1, both pages

1. As a user, I want the sidebar with the "§" mark, the "paragraph82b" wordmark, the project box, the "Prüfablauf"
   steps and the connection state to stay as it is, so that the product I know stays recognisable.
2. As a user, I want "Änderungen anwenden" and the number of waiting changes in a bar that stays at the top while I
   scroll, so that I can apply my changes from anywhere on the page.
3. As a user, I want every message (a refusal with its button, an apply or reset notice) in one place under that bar,
   newest on top, at most three, so that I always know where to look.
4. As a user, I want a message with a button to stay 6 s, longer while my pointer is on it, and a plain message 3 s,
   so that I have time to act without messages piling up.
5. As a user, I want a refusal to say why the action was refused, so that I understand what happened.
6. As a user, I want a refusal whose cause I can change to offer one button that makes the change and then does the
   action, so that I decide in one click (e.g. "1 Beilage zu Aktenseite ändern und zusammenführen").
7. As a user, I want a refusal whose cause I cannot change (a join at a batch start, a page not read or failed) to
   say why, without a button, so that I am not offered something that cannot work.
8. As a user, I want the pages in my system's light or dark mode, with page "paper" staying light, so that they fit
   my screen.
9. As a user, I want each classification dot to carry a symbol as well as a colour, so that I can tell them apart
   without relying on colour.
10. As a phone user, I want dots of 20 px with a tap area of at least 44 px and every function reachable, so that I
    can work on a phone.
11. As a user, I want loading to show skeletons, an empty list to say in one sentence what to do next, an error to
    show inline with "Erneut versuchen", and a lost connection a quiet banner that clears itself, so that I always
    know the state.
12. As a user who prefers reduced motion, I want motion replaced by short cross-fades, so that nothing moves that I
    did not ask for.
13. As a user, I want a switch "Nach Stapel" on both pages, remembered in my browser, so that I can see my files and
    documents by batch or across batches.

Slice 1, upload page

14. As a user, I want to drop files or a whole folder on one drop zone, or choose them with one button "Auswählen"
    and its menu "Dateien" / "Ordner", so that there is one way in.
15. As a user, I want to see "x von y Dateien", a progress bar and "Abbrechen" while uploading, so that I know how far
    it is and can stop it.
16. As a user, I want a thumbnail for each arriving file to fade in (photos from my local file, PDFs as a tile with
    their page count), so that I see that things arrive.
17. As a user uploading many files, I want the thumbnails in one line, the newest at the right and the oldest sliding
    out at the left, with a "+ n" tile counting the files not shown, so that a large folder does not fill the page.
18. As a user, I want "+ n" to take me to the new files in "Ihre Uploads", so that I can see all of them.
19. As a user, I want the thumbnail line to stay after the upload until I reload, so that I can still see what came.
20. As a user, I want a result line "n übernommen · n nicht übernommen · anzeigen", and the refused files with their
    reason, so that I know what the app did not take.
21. As a user, I want refused files listed until I reload, without being stored, so that I can act on them now.
22. As a user, I want "Ihre Uploads" to grow while files arrive, so that I do not wait for the end to see them.
23. As a user, I want "Ihre Uploads" as a tree: "Noch nicht gestartet" for files not started yet, then one row per
    batch, newest first, each opening into its folders, files and pages, so that I find a page where I put it.
24. As a user, I want each file row to show kind, page count, upload date and status, so that I see each file's state.
25. As a user, I want each page of an opened file with its classification dot, and the dot's menu to change it, so
    that I can correct a classification where I see the page.
26. As a user, I want the switch off to show folders across all batches, the same folder from two batches as one,
    files sorted by batch, then path, each with its batch tag, so that I see my folder structure as a whole.
27. As a user, I want the used page quota as one line, so that I know how much is left.

Slice 1, processing page

28. As a user, I want a stepper with four bullets ("Dateien in Seiten zerlegen", "Auslesen und Einstufen", "Für die
    Suche aufbereiten", "Dokumente bilden") joined by bars, so that I see the stages my files run through.
29. As a user, I want the bar after a bullet to fill with that stage's progress, every running bullet to show a ring,
    and "x von y Seiten" and a red "n fehlgeschlagen" under each, so that I see stages running side by side.
30. As a phone user, I want the stepper stacked vertically below 860 px, with the counts beside each bullet, so that
    it fits.
31. As a user, I want one line of counts (Dateien, Seiten, Dokumente) and "Verarbeitung starten" above the stepper,
    so that I see the whole at a glance.
32. As a developer, I want the stage reset in one "⋯" menu at the top right of the stepper card, one entry per stage,
    marked as a development tool, so that it is out of the way of users.
33. As a developer, I want a reset to set its stage and every later stage back to waiting, so that the stepper shows
    what will run again.
34. As a user, I want "Dokumente" as the page's main list, a table with Dokument, Seiten, Quelle ("file · S. 12–40")
    and Zustand, so that I can read and check the documents.
35. As a user, I want each batch to start with a band "Stapel n" and its counts of documents and pages, and a gap
    before the next batch, so that batches do not run into each other.
36. As a user, I want a document with an unsure border to have a gold left edge and "Grenze bitte prüfen", so that I
    know where to look.
37. As a user, I want a document's Beilagen folded into it: shown while it is open, and a "Beilage" badge ("2
    Beilagen") on it while it is closed, so that the list stays short.
38. As a user, I want to open a document into a strip of its pages, so that I can check its borders.
39. As a user, I want the gap between two pages to show a line with "Hier trennen" on hover or focus and split there
    on click (on a phone: first tap shows, second splits), so that splitting is direct.
40. As a user, I want "Mit vorigem zusammenführen" in the open document's row, before the page count, so that I join
    it where I see it.
41. As a user, I want my own split marked ("Ihre Trennung") with "Trennung: Vorschlag (…)" to set it back, so that I
    can tell my borders from the app's and undo them.
42. As a user, I want each reset to "Vorschlag" to name what it resets ("Einstufung: Vorschlag (Aktenseite)",
    "Trennung: …"), with one user mark per kind (ring on the dot, marker on the line), so that I know what I undo.
43. As a user, I want a page changed but not applied to carry a clock mark, so that I see what waits.
44. As a user, I want "Ohne Dokument" as a greyed row like a document, with its page count and the reasons, closed by
    default, so that pages outside documents are visible but quiet.
45. As a user, I want the switch off to show one list of all documents in Akt order, the first document of each batch
    with its batch tag, and one "Ohne Dokument" row at the end with each page's batch, so that I read the Akt as one.
46. As a user, I want a join refused at a change between Aktenseiten and Beilagen to offer "n Beilagen zu Aktenseiten
    ändern und zusammenführen", so that I resolve it in one click.

Slice 2, moves

47. As a user, I want to drag a page from one document into another, or to another place in the same document, so
    that I fix a page in the wrong place directly.
48. As a user, I want to select pages (click, Shift-click a range, Ctrl/Cmd-click to toggle; on a phone "Auswählen"
    with checkboxes), also across documents, so that I move several at once.
49. As a user, I want a bar with "Verschieben nach …" and "Auswahl aufheben" while pages are selected, so that I can
    move without dragging (keyboard, screen reader, phone).
50. As a user, I want several pages moved together to land in view order as one step, so that one undo takes them
    back.
51. As a user, I want "Verschieben nach …" to place a page into a gap its read page number fits, else at the end of
    the document with the gold mark "Position prüfen", so that most pages land right and the rest are flagged.
52. As a user, I want "Position prüfen" cleared by a drag or by "Passt so", so that I confirm the place.
53. As a user, I want a drag whose place the page numbers clearly contradict to get "Position prüfen: S. 1 passt vor
    S. 2 · Dorthin" or "Passt so", so that a slip is caught.
54. As a user, I want pages moved into any document of the project, whatever the batch, so that a page uploaded later
    can join its document.
55. As a user, I want a move refused when the classification does not fit the target document, with "n Beilagen zu
    Aktenseiten ändern und verschieben" as one step, so that I resolve it in one click.
56. As a user, I want a page I placed after another to stay when that other page moves away, and a note "1 Seite blieb
    zurück · Mitnehmen" to take it along in the same step, so that both of my cases work.
57. As a user, I want a document emptied by moves to show "leer · wird beim Anwenden entfernt" until applied, so that
    I see what will happen.
58. As a user, I want, while dragging, the list to scroll at its edges, a closed document to open after I hold over
    it about 0.5 s, and a drop on a closed document's row to work like "Verschieben nach …", so that long lists work.
59. As a user, I want a drop outside any document to change nothing, so that a slip is harmless.
60. As a user, I want Verwerfen pages in "Ohne Dokument" to be draggable via "zu Aktenseite ändern und verschieben",
    and pages not read, failed or not grouped to say why they cannot move, so that I can rescue a page.
61. As a user, I want a moved page to carry an arrow mark and "Position: Vorschlag (…)" to put it back, so that I can
    tell and undo my moves.
62. As a user, I want moves to wait for "Änderungen anwenden" and to survive resets and reruns, like my other
    corrections, so that processing again never loses them.

Slice 2, history

63. As a user, I want a "Verlauf" button in the action bar opening a panel from the right (a sheet from the bottom on
    a phone) without dimming the page, so that I can look at my changes while working.
64. As a user, I want every change, newest first, with what, where, when and whether it waits or is applied, so that
    I can follow what I did.
65. As a user, I want each "Änderungen anwenden" as a separator in the history, so that I see what was applied when.
66. As a user, I want to undo any step: a waiting step simply goes away, an applied step's undoing becomes a waiting
    change, so that undo follows the same rules as changes.
67. As a user, I want undoing a step that later steps build on (the same object changed later) to list those steps,
    highlighted, and undo them together after I confirm, so that nothing is left inconsistent.
68. As a user, I want the history to load the last 50 steps and more as I scroll, so that it stays fast.
69. As a user, I want a step whose page was removed to stay greyed "Seite entfernt" and not undoable, so that the
    history keeps its record.
70. As a user, I want a combined step ("ändern und verschieben") to be one entry undone as one, so that the history
    matches what I did.

## Implementation Decisions

General

- **Branding.** The sidebar component stays as built: logo, wordmark, project box, "Prüfablauf" navigation,
  connection state. The page actions move into a sticky bar at the top of the content, with a gradient fade instead
  of a border line, its buttons aligned with the logo.
- **Tokens.** All colours become CSS variables with dark variants (navy `#13263B` and gold `#C8892B` kept; neutral
  surfaces; colour only for meaning; status colours with tints; dot colours per classification). Type scale 12–30,
  radii 4/8/12, pills. Dark mode follows `prefers-color-scheme`, no switch; "paper" (page thumbnails) stays light.
  `prefers-reduced-motion` and `prefers-reduced-transparency` are honoured.
- **Fonts.** `system-ui` and `ui-monospace` replace Inter and JetBrains Mono from Google Fonts (a decision for
  Thomas, GDPR).
- **Classification dot.** Colour plus symbol per value: Aktenseite check, Beilage bookmark, Verwerfen cross, not read
  hollow, failed "!". 20 px on a phone, hit area at least 44 px. A user's choice adds a gold ring; waiting adds the
  clock mark.
- **Messages.** One stack under the action bar at the top right, newest first, at most three; with a button 6 s,
  paused while hovered and 2 s more after the pointer leaves; plain 3 s; refusals are styled as errors and announced
  (`role="alert"`). The selection bar (slice 2) stays at the bottom centre.
- **Refusal rule (general).** Every action refused for a reason the user can change names the reason and offers one
  button that makes the change and performs the action. In slice 2 this is recorded as one history step and undone
  together. Refusals whose cause the user cannot change say why, without a button.
- **Reset labels.** Each reset to the suggestion names its kind: "Einstufung: Vorschlag (X)", "Trennung: Vorschlag
  (…)", "Position: Vorschlag (…)" (slice 2). The labels built in T-46 and T-55 are renamed alike. One user mark per
  kind: ring on the dot, marker on the split line, arrow on a moved page.
- **Batch switch.** "Nach Stapel", on by default, one setting for both pages, kept in the browser's local storage.
  On the upload page it sits at the right of the "Ihre Uploads" header; in "Dokumente" beside "Auswählen".
- **States.** One pattern on both pages: skeleton rows while loading; empty with one sentence and the next action;
  inline error with "Erneut versuchen"; lost live connection as a quiet banner that clears itself.
- **Motion.** Slice 1 uses CSS transitions only (fades, the chevron, the split line). Slice 2 adds Motion for React,
  only where things are dragged (cards, selection, drop targets), springs without bounce by default.
- **Phone.** One breakpoint at 860 px: the sidebar becomes the top row, the stepper stacks vertically (thin bars that
  fill downwards), the history becomes a bottom sheet. Tables do not scroll sideways: a document row puts Quelle and
  Zustand on lines below its title; a file row keeps Datei, Seiten and Status and drops Art and Hochgeladen. A closed panel or sheet is hidden from focus, not only moved off screen.
  (Checked in the prototype with local screenshots at 390 px, 2026-12-14.)

Upload page (slice 1)

- **Drop zone.** Takes files and folders; one "Auswählen" button with a menu "Dateien" / "Ordner"; the second button
  goes (T-43 item 2).
- **Progress.** "x von y Dateien", bar, "Abbrechen", "n abgebrochen" after a stop. Thumbnails: photos read from the
  local file (no request), PDFs a tile with the page count. One line: as many tiles as fit the width, recomputed on
  resize; newest at the right; a "+ n" tile first when files do not fit; only visible tiles load their preview.
  "+ n" scrolls to "Ihre Uploads" and opens "Noch nicht gestartet". The line stays until reload.
- **Result.** "n übernommen · n nicht übernommen · anzeigen" opens the refused and left-out files with name and
  reason. They are not stored and show until reload (T-43 item 3).
- **"Ihre Uploads".** A tree moved here from the processing page: "Noch nicht gestartet" (files without a batch, only
  while there are any), then one row per batch "Stapel n", newest first, › folder › file › pages. File row columns:
  Datei, Art, Seiten, Hochgeladen (the file's upload date), Status. An opened file shows its pages as tiles with the
  classification dot and its menu. The tree refreshes while files arrive (T-43 item 1).
- **Switch off.** Folders across batches, sorted by name; the same relative folder path from several batches is one
  folder; files sorted by batch, then path, each with a batch tag; files without a batch carry no tag.
- **Quota** as one line with a thin bar.

Processing page (slice 1)

- **Head.** One line of counts (Dateien, Seiten, Dokumente) and "Verarbeitung starten"; the run choice dialog stays as
  built.
- **Stepper.** Four bullets in job order: "Dateien in Seiten zerlegen", "Auslesen und Einstufen", "Für die Suche
  aufbereiten", "Dokumente bilden". Done: green with a check; running: a ring; waiting: grey with its number. The bar
  after a bullet fills with that stage's progress; under each bullet "x von y Seiten" and a red "n fehlgeschlagen".
  No time estimate.
- **Backend change.** "Dokumente bilden" becomes a stage in the status API, counting from the existing data of
  `decide_border` and `assemble_document`; no schema change.
- **Bullets.** Not clickable in T-86. Rule for later stages: a stage's bullet itself, whatever its state, opens the
  view of what that stage produced, only when that view needs a page of its own (e.g. document classification, T-24).
- **Reset.** The per-stage reset controls go; one "⋯" menu at the top right of the stepper card, "Nur Entwicklung",
  one entry per stage, shown only where the settings allow resets. The stepper shows the reset stage and every later
  stage as waiting.
- **"Dokumente".** The "Upload | Dokumente" toggle goes. A table (Dokument, Seiten, Quelle, Zustand). Per batch a
  band "Stapel n" with "n Dokumente · n Seiten" and a 14 px gap before the next batch (no date: a batch has none).
  Document rows: chevron, title, "Beilage" badge on Beilage documents; unsure border: gold left edge and "Grenze bitte
  prüfen"; user border: chip "Ihre Trennung" with the menu entry "Trennung: Vorschlag (keine Trennung)"; waiting
  count. Beilage documents (attached to the document before them) show only while that document is open; a closed
  parent carries the badge "Beilage" or "n Beilagen". A Beilage document with no document before it in its batch
  stays a row of its own.
- **Page strip.** An open document shows its pages as cards with the dot. Between two cards a gap of at least 24 px:
  hover or focus shows a vertical line and "Hier trennen", click splits; on touch the first tap arms, the second
  splits. A gap where the app's border was removed by the user shows the joined marker with its reset menu.
  "Mit vorigem zusammenführen" sits in the open document's row, before the page count.
- **Join refusal.** At a batch start: refused, no button. At a change between Aktenseiten and Beilagen: the refusal
  names both sides and offers "n X zu Y ändern und zusammenführen": the joined document's pages take the
  classification of the document before it (classification corrections), then the join (border correction).
- **"Ohne Dokument".** A greyed row (muted, italic name) per batch with its page count and the reasons in the Quelle
  column, closed by default, opening into its pages. Switch off: one list of all documents in Akt order, no bands, a
  batch tag on each batch's first document, one "Ohne Dokument" row at the end with each page's batch.

Slice 2, moves

- **Correction.** A move or reorder is a correction of the moved page: "comes after page Q" (or "before page Q" when
  first in its document). The page lands in whichever document holds Q, also after documents are rebuilt; documents
  get no stable identity. One current row per page (ADR 0009); waits for "Änderungen anwenden"; survives resets and
  reruns; "Position: Vorschlag (…)" deletes it. Several pages moved together are chained in view order.
  `PAGE.position` is changed by moves, `PAGE.sequence` never (`Data_Model.md`).
- **ADR 0009 amendment (Proposed, for Andreas and Thomas).** Consequences, second item, amended: "Documents are
  rebuilt on a rerun or reset, so a correction of a document's content is anchored to pages: a move is stored as the
  page the moved page follows (or precedes, when first); the page lands in whichever document holds that page. Key
  infos and requirements decide their anchor when they are first corrected." The accepted ADR is changed only after a
  person approves the wording.
- **Apply.** `assemble_document` puts a moved page where its correction says; grouping keeps deciding the app's
  borders; a document left empty is removed. The steps after it follow as for border changes.
- **Placement ("Verschieben nach …").** Computed by the backend: a page goes into a gap its read page number fits
  (neighbours by number present, itself missing); otherwise at the end with the mark "Position prüfen". Several pages
  each so, the rest at the end in view order. The mark is kept with the move correction and cleared by a drag or
  "Passt so".
- **Off check (drag).** Computed by the backend: a drag is clearly off when the page's read number does not fit
  between its new neighbours' numbers; the answer carries "Position prüfen: S. n passt vor S. m" and the fitting
  place for "Dorthin" (same step), or none. A group is checked at its first and last page.
- **Refusals.** Mixed classifications in a selection, or a classification that does not fit the target document: the
  backend refuses with the counts; the button changes the classifications and moves, as one step. Pages not read,
  failed or not grouped cannot be moved.
- **Left behind.** When a moved page Q had a page placed after it by hand, that page stays (it follows Q's
  predecessor) and the answer names it; "Mitnehmen" moves it along within the same step.
- **Endpoints (new).** Move pages (pages, target document or anchor page, optional combined change), confirm position
  ("Passt so"), history (paged, 50 per page), undo (a step, with its dependents after confirmation). Names and shapes
  are decided in the tickets.
- **Drag in the browser.** With Motion for React (pointer based, so it works on touch), the grab offset kept; auto-scroll near the list's edges;
  holding about 0.5 s over a closed document opens it; a drop on a closed row works like "Verschieben nach …"; a drop
  outside does nothing and the card springs back.

Slice 2, history

- **Source.** The history reads EVENT; CORRECTION stays one current row per object and kind (ADR 0009 unchanged).
  Split and join events also record old and new border; moves record old and new anchor; combined steps are one event
  with their parts.
- **Undo.** Sets the object back to its value before the step (writes, replaces or deletes the correction row) and
  records a new event. Undo of a waiting step clears its mark; undo of an applied step becomes a waiting change.
- **Dependents.** Step B builds on step A when B changed the same object (page classification, border, page position)
  later. The backend returns A's dependents; the panel highlights them and, after confirmation, undoes all, newest
  first. The list shows only when there are dependents.
- **Panel.** From the right without a scrim, leaving the same way; a bottom sheet on a phone, pulled down to close.
  Newest first; each step: what, where, when, waiting or applied; "Änderungen anwenden" as a separator; a step whose
  page was removed greyed "Seite entfernt", not undoable. No "who" until sign-in exists (all changes are under the
  development user today).

## Testing Decisions

- A good test acts as the user does and checks what the user sees and what the server receives or answers; it does
  not look at component internals, CSS classes or state.
- **Frontend seam: the two pages.** Page-level tests with Vitest, Testing Library and MSW, extending the existing
  `page.test.tsx` of the upload and processing pages; no tests per component. The sidebar keeps its own test.
- **Backend seam: the HTTP API.** Integration tests through the app against the test services, as
  `test_border_corrections.py` and `test_pages_without_document.py` do. Slice 1: the "Dokumente bilden" stage in the
  status answer. Slice 2: move (placement by number, off check, refusals with counts, combined steps, left-behind
  pages, crossing batches, survival of a reset and a rerun, apply), confirm position, history (paging, separators,
  removed pages) and undo (waiting and applied steps, dependents).
- **Rules on the server.** Placement, the off check, dependents and combined steps are computed in the backend and
  tested only there; the frontend tests check that their results are shown.
- **Playwright.** One flow per drag of slice 2: a drag into another document; holding over a closed document until it
  opens. Everything dragging shares with "Verschieben nach …" is tested in Vitest through "Verschieben nach …".
- **Made-up data only** in all tests (Core rule 6).

## Out of Scope

- Anything shown in the "Mein Betrieb" mockup but not built: tiers and prices, "Vorprüfung", OCR quality, Auflagen,
  onboarding comparison, Ablage tabs and fields, type recognition, time estimates.
- Clickable stage bullets (the rule above applies when a stage needs its own view).
- "Who" in the history (needs sign-in).
- Storing refused files (T-43 item 3 option b); the rest of T-43.
- Paging and group filters of long lists (T-26); file removal before processing (T-27).
- Merging batches on a reset (asked and dropped, round 12).
- A light/dark switch.

## Further Notes

- For Thomas: the system font (GDPR); the new design before prod; slice 2's concept (moves, history, undo) and the
  ADR 0009 amendment before prod.
- `Data_Model.md` gets the move correction, the event details for split, join and moves, and the history and undo
  endpoints in the tickets that build them.
- Wording not yet confirmed by Andreas: "n Beilagen" on a closed parent (the plural).
- The prototype is throwaway; it is kept as the primary source of its decisions on the canvas linked above and in Git
  on the branch `t86-prototype` (`prototypes/T-86/`, never merged).

## Tickets

Cut 2026-12-14 (Andreas: "yes to all"). Each ticket is tested at the seams in "Testing Decisions"; all test data made up.

### T-88: Look and shell of both pages

**What to build:** both pages in the new look with their current content: colour tokens with dark variants, system
fonts, the classification dot with colour and symbol, the sticky action bar ("Änderungen anwenden", waiting count),
one message stack under it, and the loading, empty, error and offline pattern. The sidebar stays as built.

**Blocked by:** none.

- [ ] Every colour is a variable with a dark variant; dark mode follows the system; paper stays light.
- [ ] `system-ui` and `ui-monospace`; no request to Google Fonts.
- [ ] Each dot shows its symbol (check, bookmark, cross, hollow, "!"); 20 px on a phone, tap area at least 44 px.
- [ ] The action bar stays at the top while scrolling, without a border line; apply and the waiting count work as before.
- [ ] Messages stack newest first, at most three; 6 s with a button (paused while hovered), 3 s plain; refusals announced.
- [ ] Skeletons, empty sentence with next action, inline error with "Erneut versuchen", offline banner, on both pages.
- [ ] Reduced motion and reduced transparency honoured; sidebar test unchanged and green.

### T-89: Upload card

**What to build:** one drop zone for files and folders with one "Auswählen" (menu "Dateien", "Ordner"); progress
"x von y Dateien" with bar and "Abbrechen"; one line of thumbnails with "+ n"; the result line naming refused files
(T-43 items 2 and 3).

**Blocked by:** T-88.

- [ ] One select button with the menu; the second button is gone; dropping a folder keeps its paths.
- [ ] Photo thumbnails from the local file (no request), PDFs as a tile with the page count; they fade in.
- [ ] One line: as many tiles as fit, recomputed on resize; newest at the right; "+ n" counts the files not shown;
      only visible tiles load a preview.
- [ ] The line stays after the upload until reload; "Abbrechen" leaves "n abgebrochen".
- [ ] "n übernommen · n nicht übernommen · anzeigen" lists name and reason; not stored; gone after reload.
- [ ] The quota is one line with a thin bar.

### T-90: "Ihre Uploads" tree on the upload page

**What to build:** the page tree moves from the processing page to the upload page: "Noch nicht gestartet" (while
there are files without a batch), then "Stapel n" newest first, › folder › file › pages with their dots and dot menu;
it grows while files arrive (T-43 item 1); "+ n" opens "Noch nicht gestartet". The processing page loses the
"Upload | Dokumente" toggle.

**Blocked by:** T-88, T-89.

- [ ] File rows: Datei, Art, Seiten, Hochgeladen, Status; an open file shows its pages with the dot.
- [ ] Changing a classification from the dot menu works as before (correction, waiting mark, apply).
- [ ] New files appear in the tree during the upload, without a reload.
- [ ] "+ n" scrolls to the tree and opens "Noch nicht gestartet".
- [ ] The processing page shows only "Dokumente"; its tests are moved, not dropped.

### T-91: Stepper with four stages

**What to build:** the stepper replaces "Stand der Verarbeitung": four bullets "Dateien in Seiten zerlegen",
"Auslesen und Einstufen", "Für die Suche aufbereiten", "Dokumente bilden", bars between them, counts under each; one
count line and "Verarbeitung starten" above; the development reset in one "⋯" menu. The status API gains the stage
"Dokumente bilden".

**Blocked by:** T-88.

- [ ] The status API returns "Dokumente bilden" with done, total and failed counts from the existing data (API test).
- [ ] Done bullet green with check, running with a ring, waiting grey with its number; the bar after a bullet fills
      with that stage's progress; "x von y Seiten" and red "n fehlgeschlagen".
- [ ] One "⋯" menu at the top right, "Nur Entwicklung", one entry per stage, only where resets are allowed; after a
      reset that stage and every later one show waiting.
- [ ] Bullets are not clickable.
- [ ] Below 860 px the stepper stacks vertically with counts beside each bullet.

### T-92: "Dokumente" list

**What to build:** "Dokumente" as a table (Dokument, Seiten, Quelle, Zustand) with a band "Stapel n · n Dokumente · n
Seiten" per batch and a gap between batches; the unsure border's gold edge and "Grenze bitte prüfen"; Beilage
documents folded into their parent with a badge; "Ohne Dokument" as a greyed row that opens.

**Blocked by:** T-88.

- [ ] Quelle reads "file · S. a–b", or "n Dateien".
- [ ] A Beilage document shows only while its parent is open; a closed parent shows "Beilage" or "n Beilagen"; a
      Beilage with no document before it in its batch is its own row.
- [ ] "Ohne Dokument" per batch: greyed, page count, reasons, closed by default, opens into its pages.
- [ ] Opening a document still shows its pages (strip restyled in T-93).

### T-93: Page strip: split, join, labels

**What to build:** in an open document, the gap between two pages shows a line with "Hier trennen" on hover or focus
and splits on click (two taps on touch); "Mit vorigem zusammenführen" sits in the open document's row before the page
count; a user border shows "Ihre Trennung" with "Trennung: Vorschlag (…)"; resets name their kind everywhere.

**Blocked by:** T-92.

- [ ] Gap at least 24 px, keyboard focusable; click splits; on touch the first tap arms, the second splits.
- [ ] Join shows only while the document is open, in its row; refusals as today (reason in the message stack).
- [ ] Menus read "Einstufung: Vorschlag (X)" and "Trennung: Vorschlag (…)"; the T-46 and T-55 labels renamed.
- [ ] Ring on a changed dot, marker on a user's line, clock on a waiting page.

### T-94: Refusals that resolve: change and join

**What to build:** the general refusal rule, first used for a join refused at a change between Aktenseiten and
Beilagen: the message names both sides and offers "n X zu Y ändern und zusammenführen", which changes the joined
document's pages to the classification before it and joins. A join at a batch start is refused without a button.

**Blocked by:** T-93.

- [ ] The button sends the classification corrections and the border correction; afterwards both wait for apply.
- [ ] A refusal at a batch start, or for pages not read or failed, has no button.
- [ ] One message shape with an optional resolving action, so later refusals reuse it.

### T-95: "Nach Stapel" switch

**What to build:** the switch on both pages, on by default, one setting kept in the browser. Off on the upload page:
folders across batches, the same folder path as one, files by batch then path with a batch tag. Off in "Dokumente":
one list in Akt order, a batch tag on each batch's first document, one "Ohne Dokument" row at the end with each page's
batch.

**Blocked by:** T-90, T-92.

- [ ] The setting survives a reload and is shared by both pages.
- [ ] Files without a batch carry no tag.
- [ ] Beilage folding and split and join work the same with the switch off.

### T-96: Move a page with "Verschieben nach …"

**What to build:** a page's menu offers "Verschieben nach …" with every document of the project; the backend stores a
move correction "comes after page Q" (or "before Q" when first) and places the page by its read page number into a
fitting gap, or at the end with "Position prüfen"; apply puts it there through `assemble_document`; a document left
empty shows "leer · wird beim Anwenden entfernt" and is removed on apply.

**Blocked by:** T-93.

- [ ] API tests: placement by number; end placement with the mark; "Passt so" clears it; moves across batches; the
      move survives a reset and a rerun; apply rebuilds both documents; "Position: Vorschlag (…)" deletes it.
- [ ] The moved page carries the arrow mark and the waiting clock.
- [ ] A move into a document whose classification does not fit is refused with the counts (resolving button in T-97).
- [ ] The move event records old and new anchor.
- [ ] `Data_Model.md` describes the move correction; the ADR 0009 wording in this spec is applied only after Andreas
      and Thomas approve it.

### T-97: Select and move several pages

**What to build:** selection by click, Shift-click range, Ctrl/Cmd-click toggle, on a phone "Auswählen" with
checkboxes, across documents; a selection bar at the bottom centre with "Verschieben nach …" and "Auswahl aufheben";
several pages land in view order as one step; refusals resolve with "n X zu Y ändern und verschieben"; a page left
behind offers "Mitnehmen".

**Blocked by:** T-96, T-94.

- [ ] API tests: a multi-page move is one step, chained in view order, placed by number where possible; mixed or
      unfit classifications refused with counts; the combined change-and-move is one step; a left-behind page is named
      and "Mitnehmen" moves it within the same step.
- [ ] Pages not read, failed or not grouped cannot be selected for a move; their reason says why.
- [ ] Verwerfen pages in "Ohne Dokument" move via "zu Aktenseite ändern und verschieben".

### T-98: Drag and drop

**What to build:** pages and selections dragged with Motion for React (pointer based, works on touch), the grab offset
kept; auto-scroll at the list's edges; holding about 0.5 s over a closed document opens it; a drop on a closed row
works like "Verschieben nach …"; a drop outside springs back; a drag clearly off by the page numbers gets "Position
prüfen: S. n passt vor S. m · Dorthin" or "Passt so".

**Blocked by:** T-97.

- [ ] API test: the off check for single pages and groups (first and last page); "Dorthin" in the same step.
- [ ] Playwright: a drag into another document; holding over a closed document until it opens.
- [ ] Reduced motion: no spring, a cross-fade.

### T-99: History panel, read only

**What to build:** "Verlauf" in the action bar opens a panel from the right without a scrim (a bottom sheet on a
phone); it lists the project's changes newest first, 50 at a time and more on scroll: what, where, when, waiting or
applied; each "Änderungen anwenden" as a separator; a step whose page was removed greyed "Seite entfernt".

**Blocked by:** T-96.

- [ ] A history endpoint reads EVENT, paged; split and join events now record old and new border (API tests).
- [ ] Combined steps show as one entry.
- [ ] No "who".
- [ ] The panel leaves the way it came; skeleton rows while loading.

### T-100: Undo with dependent steps

**What to build:** each history step can be undone: a waiting step's mark goes away, an applied step's undoing becomes
a waiting change; when later steps changed the same object, the panel lists them highlighted and, after confirmation,
undoes all, newest first.

**Blocked by:** T-99, T-97.

- [ ] API tests: undo of a waiting and of an applied step; dependents of a step; undo of a combined step as one; undo
      records an event; a step with a removed page cannot be undone.
- [ ] The confirmation names the number of dependent steps; the list shows only when there are any.
- [ ] Undo of a move brings an emptied document back.
