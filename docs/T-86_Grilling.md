# T-86 grilling: redesign of the upload page and the "Dokumente" view

Status: grilling in progress, rounds 1–15 answered (round 4 after the lookup); frontier empty; shared understanding confirmed by
Andreas ("yes", 2026-12-14). Prototype: private design canvas "T-86 prototype: Upload und Dokumente"
(https://claude.ai/artifact/Q3eTPFLVbMjXzJXAKTH9Sh), made-up data, slice 2 tagged; feedback rounds 11–13 answered
(batch switch, Beilagen folding, thumbnail row); seams and labels rounds 14–15. Spec: `docs/T-86_Redesign_Spec.md`.
Started 2026-12-14 (Andreas). Skills: `grilling`, `apple-design`; the next session also loads `domain-modeling`.

Each round lists the question as asked, the recommendation given with it, and Andreas's answer verbatim. "yes" accepts
the recommendation. The verbatim answers are also in the T-86 entry of `TASKS.md`.

## Before the next round (open corrections)

Rounds 2–4 were asked without a lookup in the domain documents. Andreas pointed this out (round 3, Q3). Before the
next round, search `docs/Data_Model.md`, `GLOSSARY.md`, `decisions/` and the specs for every noun of the open
questions, and correct the questions where the model already decided something.

Found so far (2026-12-14):
- **Moves are planned.** `PAGE.position` "changed by moves", `PAGE.sequence` "never changed by moves" (Data_Model
  l.226–227); the table of user changes has "Move page to another document" and "Reorder pages in a document"
  (l.29–30); `EVENT.event_type` names `page_moved` (l.395); `CORRECTION.kind` says "page order follows" (l.246).
  Round 3 Q3's "data model change, probably an ADR" was wrong; round 4 Q1 replaces it.
- **History has a source.** `EVENT` holds user actions with `details` "old and new values" and `user_id`
  (l.390–399). The history sidebar (round 3 Q5) can read from it; check what is written today.
- **Undo conflicts with round 3 Q5.** CORRECTION: "A later correction of the same object replaces the row; undoing
  it deletes the row" (l.97, ADR-paragraph-82b-0009). Round 3 Q5 decided "undo adds a counter-change, the history
  never loses anything". Settle how both fit (the counter-change lives in EVENT, the CORRECTION row is deleted or
  replaced?) before the spec.
- Not checked yet: `decisions/ADR-paragraph-82b-0009-corrections-kept-as-data.md` in full; the specs
  `docs/Grouping_and_Classification.md`, `docs/Corrections_as_Data.md`, `docs/Waiting_Changes.md`,
  `docs/Retry_and_Run_Choice.md` for history, undo and moves; `GLOSSARY.md` terms Suggestion, Correction.

## Inputs

Current state (source `550b1a7`, on dev since 2026-12-14):
- Upload page `frontend/app/unterlagen/page.tsx`: header with "Weiter zur Verarbeitung", quota card, upload card
  (drop zone with "Dateien auswählen", a second button "Ordner auswählen" below, progress, result), "Ihre Uploads"
  table (Datei, Art, Seiten, Hochgeladen am, Status) that does not refresh while an upload runs.
- Processing page `frontend/app/verarbeitung/page.tsx`: status callouts, run choice dialog, card "Stand der
  Verarbeitung" (4 KPIs, one progress row per stage, development reset), card "Seiten" with a toggle
  `Upload | Dokumente` over one tree component. "Dokumente": batch > document > attachments, "Ohne Dokument";
  document rows with "Mit vorigem zusammenführen"; page tiles with the classification dot and "Hier trennen".
- Stages in the status API (`backend/app/api/main.py` `STAGES`): "Dateien in Seiten zerlegen", "Auslesen und
  Einstufen", "Seiten für die Suche aufbereiten"; grouping (`decide_border`, `assemble_document`) has no stage row.
- Styling: plain CSS (`app/globals.css`), navy and gold, Inter and JetBrains Mono from Google Fonts, dark mode by
  `prefers-color-scheme`, dot and state colours hard-coded without dark variants, one breakpoint (860 px), no
  animation library.
- `docs/Processing_Page_Redesign.md` (T-46) decided the tree, dots, "Änderungen anwenden"; left open: look of the
  user mark, colour-blind support, dot size on a phone, the stage bar.

Mockups (claude.ai artifacts shared with Andreas, made by others; inspiration only):
- "paragraph82b MVP Stufe 4": the minimal working version; today's styling follows it.
- "paragraph82b Mein Betrieb" (more detailed): a 6-step stepper per run (dot 28 px, done green with check, running
  with a spinning ring, waiting grey with number; a static 2 px connector, green when done; a small bar under the
  running step; overall line "Schritt 2 von 6 · x von y Seiten"); upload rows that open into a strip of page
  thumbnails; documents as a flat table with a gold left edge on rows to check; token set (navy `#13263B`, gold
  `#C8892B`, status colours with tints, type scale 12–30, radii 4/8/12, pills, dark mode with light "paper").
  It has no split and join, no "Vorschlag", no classification dots, no "Ohne Dokument".
  Out of scope (shown there, not in the code): package tiers and prices, "Vorprüfung" (duplicates, blurry, empty
  pages), OCR quality, Auflagen, Onboarding comparison, Ablage tabs and fields, type recognition, time estimates.

Andreas's rule for the whole task (round 1): take inspiration from "Mein Betrieb", "however do not add stuff whats
not covered in code yet, this will follow with implementation of these features".

## Round 1

Answer: "1 yes, also take some ideas over from the shared artifact, like a loading bar between the bullets etc and
the bullets representing the stages the files run through, 2 b, 3 yes but you can also take some ispiration out of
the more detailed artifact mvp4 is the minimal working version, however do not add stuff whats not covered in code
yet, this will follow with implementation of these features, 4 yes, 5 yes note that as a decision for thomas, 6 yes,
7 yes, 8 yes,"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | What should the redesign fix: (a) dated look, (b) flow hard to follow, (c) phone use, (d) feedback feels dead? | All four, in the order b, a, d, c | Yes; plus the stage bullets with a bar between them from "Mein Betrieb" |
| 2 | Only the look (a), or layout and flow too (b)? | b; functions stay as built, no new features | b |
| 3 | Does Thomas confirm the new design before prod? | Yes; Andreas decides during the work | Yes; "Mein Betrieb" may inspire, nothing beyond the code |
| 4 | Keep navy and gold, refine around it? | Yes: neutral surfaces, colour only for meaning, all colours as variables with dark variants | Yes |
| 5 | System font instead of Inter from Google Fonts (IP to Google, GDPR)? | Yes, `system-ui` | Yes; a decision for Thomas |
| 6 | Desktop main target, phone fully usable? | Yes | Yes |
| 7 | T-86 takes over T-43's upload page flaws (list stays old during upload, two select buttons, refused and skipped files shown nowhere)? | Yes; T-43 keeps the rest | Yes |
| 8 | A throwaway interactive prototype first, then the spec? | Yes | Yes |

## Round 2

Answer: "1 yes, 2 yes, 3 yes, 4 yes, 5 yes, 6 yes, 7 i actually dont know yet what comes with it, 8 yes, additional
id like the split to show a line between the page cards which is clickable, also make pages drag and drop into other
documents, keep a history of all changes which can be opened in a sidebard, each individual step of the sidebar can
be reverted, if steps build up on another notity the user that reverting the bottom step also has the top steps
reverts as consequences"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | Stepper stages | Four bullets in job order: "Dateien in Seiten zerlegen", "Auslesen und Einstufen", "Für die Suche aufbereiten", "Dokumente bilden" (`decide_border` and `assemble_document`); "Dokumente bilden" becomes a stage in the status API (small backend change, existing data); later mockup stages wait | Yes |
| 2 | Stages run side by side (job pool): the bar between two bullets fills with the progress of the stage on its left? | Yes; every running bullet shows its ring; "x von y Seiten" and red "n fehlgeschlagen" under each; no time estimate (no measured rate) | Yes |
| 3 | One stepper per project at the top of the processing page replaces "Stand der Verarbeitung"? | Yes; KPIs become one line (Dateien, Seiten, Dokumente); the development reset moves into a menu per bullet; no stepper per upload (no per-batch numbers) | Yes |
| 4 | The "Upload" tree moves to the upload page (upload rows open into folder, file, pages; dots changeable there); the processing page shows stepper, run and apply, and "Dokumente" as main content; the toggle goes | Yes; "Änderungen anwenden" and the waiting count on both pages | Yes |
| 5 | Documents view keeps the tree; document rows as table lines (Dokument, Seiten, Quelle "file · S. 12–40", state; unsure border with gold left edge and "Grenze bitte prüfen"); an opened document is a page strip with "Hier trennen" in the gap and "Mit vorigem zusammenführen" at its start | Yes | Yes |
| 6 | Take over the mockup's token set with system fonts (`system-ui`, `ui-monospace`), dark mode with light "paper" | Yes; dot and state colours become tokens with dark variants | Yes |
| 7 | Motion with CSS only, no new dependency? | Yes | Not decided; answered in round 3 Q7 |
| 8 | Upload card shows thumbnails fading in as files arrive? | Yes for photos (local file, no request); PDFs a plain tile with page count; counts, bar, "abgebrochen", list growing as files arrive (T-43) | Yes |

Additions by Andreas: a clickable line between page cards for the split; drag and drop of pages into other
documents; a history of all changes in a sidebar; each step can be undone; when steps build on each other, undoing
the lower one undoes the upper ones too, and the user is told.

## Round 3

Answer: "1 yes, you can note slice 2 design ideas where its functionality is added, i did not keep the scope of the
tasks in mind, my bad, 2 yes, 3 didnt the data model already plan ahead of that with the sections and page splits
and ordering?, 4 yes, 5 yes, 6 yes, 7 b,"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | Slice 1: the redesign (rounds 1–2 plus the split line). Slice 2: drag and drop, history with undo; Thomas confirms slice 2's concept before prod | Yes | Yes; slice 2 design ideas are noted where that functionality is added |
| 2 | Split line: the gap between two page cards is a click target; on hover or focus a vertical line with "Hier trennen"; a user border shows a solid line with the user mark and "Vorschlag"; on a phone first tap shows, second splits | Yes; gap at least 24 px | Yes |
| 3 | A move to a non-neighbouring document: (a) any page into any document, new correction overriding borders, data model change, probably an ADR; (b) only neighbouring moves | a | Question back: the data model already plans moves. Correct; see "Before the next round" and round 4 Q1 |
| 4 | Every page also gets "Verschieben nach …" with a document list (phone, keyboard, screen reader) | Yes | Yes |
| 5 | History per project, newest first: classification changes, splits and joins, moves, returns to "Vorschlag"; each step shows what, where, who, when, waiting or applied; undo adds a counter-change that waits for "Änderungen anwenden"; sidebar opens from both pages, does not block | Yes | Yes; conflicts with the CORRECTION rule "undoing deletes the row", see "Before the next round" |
| 6 | Step B builds on A when B acts on what A created; undoing A lists every dependent step, highlighted, and after confirmation undoes them together, newest first | Yes | Yes |
| 7 | Motion: (a) CSS and browser drag and drop (ghost image, cards jump, weak on touch); (b) Motion for React, only where things are dragged | b | b |

## Lookup (done 2026-12-14, second session)

- CORRECTION: one current row per object and kind, "No history table" (`Corrections_as_Data.md`); ADR 0009 rejected
  "an event history of every correction" as the store of corrections.
- EVENT already logs user actions: `page_classification_changed` with `from` and `to` (`backend/app/api/main.py`);
  split and join record page and user only (`Data_Model.md` v52). Every change is recorded under `DEV_USER_ID`: no
  sign-in yet.
- Glossary: a waiting change is "A correction, or its undoing"; undo before applying clears the mark
  (`Waiting_Changes.md` #16).
- ADR 0009 Consequences: documents are rebuilt, so their correction needs an identity that survives the rebuild,
  "decided when the first such correction is built": moves are that first one. Moves break "a document stays a
  stretch in Akt order" (`Grouping_and_Classification.md` l.213). Moving, reordering, taking a page out, documents
  from free pages are "Left out" there (l.228) and have no task: T-86 slice 2 takes moves and reordering.
- Source main checkout is `a77edbb`, not `550b1a7`; split and join checked against `Data_Model.md` v52 only.

## Round 4 (corrected after the lookup)

Answer: "1 yes, 2 yes, 3 yes, 4 if an object is undone on which other actions build up, yes, 5 i dont get it,
reordering is only interesting in documents or do i get something wrong and if i do reordering i know from which doc
it came and in which it goes, 6 where would it go then?, 7 yes, 8 yes, 9 yes". Q5 and Q6 explained and asked again:
"5 basically writing up which page it followed in the in doc sequence? 6 ok".

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | History and undo: CORRECTION stays one current row per object (ADR 0009 unchanged); the history sidebar reads EVENT; undo sets the object back to its value before the step (writes, replaces or deletes the correction row) and records a new event; split and join events also record old and new border | Yes; no ADR | Yes |
| 2 | "Who" left out of the history until sign-in exists (all changes are `DEV_USER_ID` today) | Yes | Yes |
| 3 | Undo of a waiting step clears its mark; undo of an applied step becomes a waiting change | Yes | Yes |
| 4 | B builds on A when B changed the same object later; undoing A lists B and undoes both; each border is its own object; moves later | Yes | Yes, the list shows only when other steps build on the undone one |
| 5 | A move or reorder is saved as "page P comes after page Q" (or "before Q" when first); the page lands in whichever document holds Q, also after rebuilds; documents get no stable identity | Yes; ADR 0009 Consequences amended; Thomas confirms with slice 2 | Asked back; see round 5 Q1 |
| 6 | A drop outside any document: (a) card springs back, nothing changes; (b) "Ohne Dokument" as drop target takes the page out | a | a ("ok") |
| 7 | Dots carry a symbol too; 20 px on a phone, hit area at least 44 px | Yes | Yes |
| 8 | Prototype: one private interactive artifact page, made-up data, slice 1 fully, slice 2 in a marked section | Yes | Yes |
| 9 | States: skeletons, empty with one sentence and the next action, inline errors with "Erneut versuchen", quiet self-clearing banner on lost connection | Yes | Yes |

## Round 5

Answer: "1 yes, 2 when is a batch formed?, 3 ok, 4 add it so slice 2, 5 yes, 6 yes,"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | A move or reorder is saved as the page the moved page follows in its document ("before Q" when first); it lands where that page is, also after rebuilds; waits for "Änderungen anwenden", survives resets, in the history | Yes; ADR 0009 Consequences amended; Thomas confirms with slice 2 | Yes |
| 2 | Moves across batches: (a) any document of the project; (b) only within the batch | a | Asked back; see round 6 Q1 |
| 3 | Page classification does not fit the target document: (a) refused with a short reason, as join; (b) allowed, the classification changes along | a | a ("ok") |
| 4 | One page per move in slice 2; several later | Yes | No: selecting several pages and moving them together is part of slice 2 |
| 5 | Slice 1 motion with CSS only; Motion for React with slice 2; all motion honours `prefers-reduced-motion` | Yes | Yes |
| 6 | Dark mode follows the system, no switch; "paper" stays light | Yes | Yes |

## Round 6

Before it, explained: a batch is formed when "Verarbeitung starten" is pressed (every ready file without a batch;
`Data_Model.md`); grouping never joins a later batch to an older document.

Answer: "1 yes, 2 yes, 3 yes, 4 yes but add a little change and retry in the error, that the user can decide quickly,
5 this might need user interaction, 2 cases i can see quickly if the doc had 1 page missing and one page wrong, the
user first adds the missing one behind the faulty page and then moves the faulty one out it should stay and the other
case would be the user wants to move both out, 6 yes but mark them as need attention or even better if they have page
numbering clues and theres a gap in the target doc and its fits place it directly there, 7 yes but maybe we need to
find a more detailed description like vorschlag fits every case but its not quickly distinguishable which action it
affected,"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | Moves go into any document of the project, whatever the batch | Yes | Yes |
| 2 | Selection: click, Shift-click range, Ctrl/Cmd-click toggle; phone "Auswählen" with checkboxes; across documents; drag and "Verschieben nach …" act on the selection | Yes | Yes |
| 3 | Several pages land together in view order, chained; one history step; undo undoes all | Yes | Yes |
| 4 | Mixed Aktenseiten and Beilagen: whole drop refused with a reason naming the count | Yes | Yes, plus an action in the error that changes the classification and retries (round 7 Q1) |
| 5 | The page P follows moves away: (a) P stays, follows Q's predecessor, within Q's step; (b) P goes with Q | a | Needs user interaction; Andreas's cases: missing page added behind a wrong page, then the wrong one moved out: the added one stays; or the user wants both out (round 7 Q2) |
| 6 | "Verschieben nach …" puts the pages at the end of the document | Yes | Yes, but marked as needing attention; better: placed straight into a gap that its page number fits (round 7 Q3, Q4) |
| 7 | A moved page has the user mark and "Vorschlag" puts it back | Yes | Yes, but "Vorschlag" must show which change it undoes (round 7 Q5) |

## Round 7

Answer: "1 yes, 2  yes, 3 yes but if dragging is clearly off like a first page goes in the middle make a user note
with a correct button, 4 yes, 5 yes,"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | The refusal offers "n Beilagen zu Aktenseiten ändern und verschieben": one click, one history step, undone together | Yes | Yes |
| 2 | P stays by default; when moving Q leaves behind a page placed after Q by hand, a short note "1 Seite blieb zurück · Mitnehmen" moves it along in the same step; no dialog before | Yes | Yes |
| 3 | "Verschieben nach …" places a page into a gap its read page number fits (neighbours by number present, itself missing), else at the end; several pages each so, the rest at the end in view order; dragging places exactly | Yes | Yes, plus a note with a correct button when a drag is clearly off by the page numbers (round 8 Q1) |
| 4 | Pages put at the end get the gold mark "Position prüfen", cleared by a drag or "Passt so"; kept with the move correction | Yes | Yes |
| 5 | Each reset names its object ("Einstufung: Vorschlag (Aktenseite)", "Trennung: …", "Position: …"); one user mark per kind (ring, line marker, arrow); T-46 and T-55 labels renamed alike | Yes | Yes |

Glossary: **Move** (Verschieben) and **History** (Verlauf) added.

## Round 8

Answer: "1 yes, 2 yes, 3 yes, 4 yes, 5 yes"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | A drag is clearly off when the page's read number does not fit between its new neighbours' numbers: gold mark "Position prüfen: S. 1 passt vor S. 2 · Dorthin" (same step) or "Passt so"; no button without a fitting place; a group checked at its first and last page | Yes | Yes |
| 2 | History shows each "Änderungen anwenden" as a separator, not undoable; no runs, retries, resets | Yes | Yes |
| 3 | History loads the latest 50 steps, more on scroll, skeleton rows | Yes | Yes |
| 4 | A step whose page was removed stays, greyed "Seite entfernt", not undoable | Yes | Yes |
| 5 | Below 860 px the stepper stacks vertically, bar vertical, counts beside each bullet | Yes | Yes |

## Round 9

Answer: "yes"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | History sidebar: desktop panel from the right, no scrim, leaves the same way; phone sheet from the bottom, pulled down to close | Yes | Yes |
| 2 | While dragging: auto-scroll at the edges; holding over a closed document about 0.5 s opens it; a drop on a closed document's row works like "Verschieben nach …" | Yes | Yes |
| 3 | A document emptied by a move shows "leer · wird beim Anwenden entfernt" until applied; undo brings it back | Yes | Yes |
| 4 | "Ohne Dokument": only Verwerfen pages can be moved, via "zu Aktenseite ändern und verschieben"; not read, failed, not grouped pages cannot be dragged, their reason says why | Yes | Yes |

## Round 10

Answer: "yes"

| Q | Question | Recommendation | Decided |
|---|---|---|---|
| 1 | One control: drop zone takes files and folders; one button "Auswählen" with a menu "Dateien", "Ordner"; the second button goes (T-43 item 2) | Yes | Yes |
| 2 | Refused and left-out files: (a) "n nicht übernommen · anzeigen" with name and reason, listed in "Ihre Uploads" until reload, not stored; (b) stored and listed for good (T-43 item 3) | a | a |

## Prototype feedback

Andreas, 2026-12-14: "im fine with it however the branding especially the logo itself should not be changed".
Decided: the navy sidebar with the gold "§" mark and the "paragraph82b" wordmark, the project box, the "Prüfablauf"
navigation with numbered steps and the connection line stay as built (`components/Sidebar.tsx`); the page actions
(Verlauf, waiting count, "Änderungen anwenden") sit in a sticky bar above the page content.

Andreas, 2026-12-14: "also the reset in the prototype wont mark the other stages as pending/waiting again". Decided
(prototype corrected, the spec states it): resetting a stage sets it and every later stage back to waiting, then they
run again in job order.

Andreas, 2026-12-14: "also id like the toast with the buttons on a more or less fixed position?" Asked: all messages
(refusals with their button, "Mitnehmen", reset and apply notices) in one place under the sticky action bar at the
top right, stacked newest first; with a button 6 s, longer while hovered; plain 3 s; the selection bar stays at the
bottom centre. Answer: "yes".

Andreas, 2026-12-14, on the join refusal at a change of classification: "einstufung ändern should be clickable" and
"and then change and move the page". Decided: the refusal names both sides and offers one button, e.g. "1 Beilage zu
Aktenseite ändern und zusammenführen": the joined document's pages take the classification of the one before, then
the join; one history step, undone together (as round 7 Q1 for moves). A join at a batch start stays refused without
a button.

Andreas, 2026-12-14: "this should be general behavior regardless of the action which is performed". Decided as a
general rule for the spec: every action refused for a reason the user can change names the reason and offers one
button that makes the change and then performs the action, recorded as one history step and undone together.
Refusals whose cause the user cannot change (a join at a batch start; dragging a page not read yet or whose reading
failed) say why, without a button. In the prototype, moves and joins against a classification follow the rule.

Andreas, 2026-12-14, on the stepper: "each stage where user functionality is needed should be reachable via clicking
the bullet point it belongs to, but only added if further funcgionality does actually need different pages for users
to work with the data"; asked back (Q1 reset menu, Q2 which bullets now), answer: "1 the green checks should be
clickable and lead to the changes each stage did if needed, like after document classification where you get a view
of all documents, their names and which files are contained, 2 a". Correction: "not necessarilay a done bullet, it could
also be pending but i meant that bullet itself, 3 yes". Decided: a stage's bullet itself, whatever its state (done,
running, waiting), opens the view of what that stage produced, only when that view needs a page of its own; no bullet
is clickable in T-86, the rule goes into the spec for later stages (e.g. document classification, T-24). The four
"⋯" under the stages go; the development reset (local and dev only) moves into one "⋯" menu at the top right of the
stepper card, one entry per stage.

Andreas, 2026-12-14: "maybe move the mit vorigem zusammenführen into the parent list row but only show it if one is
opened". Then: "move it infront of the seiten count". Done in the prototype: the button sits in the document's
row, at the end of the title cell right before the page count, and shows only while that document is open; the page
strip no longer has it.

Andreas, 2026-12-14: "make the ohne document behave like the other parents, its fine greyed but collapsible as well".
Done in the prototype: "Ohne Dokument" is a row like a document row, greyed (muted text, italic name), with its page
count and the reasons in the source column; collapsed by default, it opens into its pages.

Andreas, 2026-12-14: "i think the batch as well as the ohne doc of the previous doc miss a little more seperation, now
it looks like they belong together". Done in the prototype: each batch starts with a header band (tinted background,
"STAPEL n", upload date, counts of documents and pages on the right); a 14 px gap in the page background separates
one batch, including its "Ohne Dokument" row, from the next. (Replaces round 2 Q5's "at its start" placement.)

## Round 11 (batch switch, after the prototype feedback)

Andreas (2026-12-14): "also i once said something about a toggle to hide batches in general". Found in
`Processing_Page_Redesign.md`, idea of 2026-12-03 ("A toggle between two views"), left out of T-46. Taken into T-86.

| Q | Question | Recommendation | Answer (verbatim) |
|---|---|---|---|
| 1 | One switch "Nach Stapel" on both pages: upload tree batch › folder › file becomes folders only across batches; "Dokumente" batch › documents becomes one list in Akt order; the choice is remembered in the browser | Yes | "id put it nex to the auswählen" (yes, placed beside "Auswählen" in the "Dokumente" header) |
| 2 | Switch off, upload page: the same folder path from two batches becomes one folder; files sorted by batch, then path; each file has a batch tag ("Stapel 2") | Yes; answers the open question "Folder view across batches" in `Processing_Page_Redesign.md` | "yes" |
| 3 | Switch off, "Dokumente": one list in Akt order, no batch bands; a batch tag only on each batch's first document (fixed border); one "Ohne Dokument" row at the end, each page labelled with its batch | Yes | "yes" |
| 4 | Default on ("Nach Stapel") | Yes | "yes, however if reset all get processes as a single batch" (withdrawn in round 12) |

## Round 12

Lookup before asking: a reset keeps each file's batch number (set on "Verarbeitung starten"); it removes stage results only.

| Q | Question | Recommendation | Answer (verbatim) |
|---|---|---|---|
| 1 | Should a reset to before the first stage clear the batch numbers, so the next start forms one batch (own task)? | Yes | "no dont da that, it was a premature thought of me" (no change: batches stay after a reset) |
| 2 | Reset menu wording "alle Stapel werden zu einem" | Yes | Void with Q1 |
| 3 | On the upload page the switch sits at the right of the "Ihre Uploads" header; one remembered setting for both pages | Yes | "yes" |

Further feedback (Andreas, 2026-12-14, with a screenshot of "Dokumente"): "make the beilage fold into the parent doc and
mark the parent if collapsed with that badge as well". Decision: a Beilage document's row shows only while the document it
is attached to is open; a closed parent carries the gold "Beilage" badge ("2 Beilagen" for more than one; the plural is
the agent's wording, not yet confirmed). A Beilage with no document before it in its batch stays a row of its own.

Prototype (version `1797249785-50e7`): switch on both pages; on the upload page with the switch off, folders merge across
batches (sorted by name), each file carries its batch tag (none while a file waits for "Verarbeitung starten"); Beilagen
fold into their parent.

## Round 13 (thumbnail row on the upload card)

Andreas (2026-12-14, screenshot of the upload card): "how does this behave if more documents than the line could hold are
uploaded?" Lookup: the row wrapped without limit; round 2 Q8 decided only that thumbnails fade in as files arrive.

| Q | Question | Recommendation | Answer (verbatim) |
|---|---|---|---|
| 1 | One line holding as many tiles as fit (recomputed on resize); the newest arrives at the right, the oldest slides out at the left; a "+ n" tile first counts the files not shown; only visible tiles load their local photo preview; bar and "x von y Dateien" stay the exact measure. Alternatives: (b) at most 2 lines, (c) a scrollable row | Yes (one line) | "yes to all" |
| 2 | A click on "+ n" scrolls to "Ihre Uploads" and opens this upload's group | Yes | "yes to all" |
| 3 | After the upload ends the row stays until reload, showing the last files that arrived | Yes | "yes to all" |

Prototype (version `1797250032-d092`): "Auswählen › Ordner …" uploads a made-up folder of 152 files to show the limit.

## Round 14 (test seams, `to-spec`)

Lookup: the source main checkout is at `a77edbb`, 25 commits behind `andreas`; split, join, "Ohne Dokument" and waiting
changes exist only on `andreas`, so the spec is written against `andreas`.

| Q | Question | Recommendation | Answer (verbatim) |
|---|---|---|---|
| 1 | Frontend seam: page-level tests per page (Vitest, Testing Library, MSW), extending the existing `page.test.tsx`; no component tests | Yes | "yes to all" |
| 2 | Backend seam: the HTTP API only, like `test_border_corrections.py` | Yes | "yes to all" |
| 3 | Placement by page number, the "clearly off" check, dependent steps and combined "change and do" steps are computed in the backend; the frontend shows the results | Yes | "yes to all" |
| 4 | One Playwright flow per drag of slice 2 (drag into another document; hold over a closed document); shared logic tested through "Verschieben nach" in Vitest | Yes | "yes to all" |

## Round 15 (batch labels)

Lookup: there is no upload object in the data model; a file has `uploaded_at` and, once started, a batch.

| Q | Question | Recommendation | Answer (verbatim) |
|---|---|---|---|
| 1 | "Ihre Uploads" (switch on): one row per batch, newest first, and above them "Noch nicht gestartet" for files waiting for "Verarbeitung starten"; each file keeps its own date; "+ n" opens "Noch nicht gestartet" | Yes | "yes to all" |
| 2 | "Dokumente" batch band: "Stapel n" with document and page counts, no date | Yes | "yes to all" |

Glossary: **Batch** (Stapel) added.

## Round 4 (first version, superseded)

Asked before the lookup was done; replaced by the corrected round 4 above.

| Q | Question | Recommendation |
|---|---|---|
| 1 | A move is a correction like the border corrections (ADR 0009): page's document and place; survives resets, waits for "Änderungen anwenden", in the history; the moved page leaves its stretch; grouping keeps deciding app borders, `assemble_document` puts the page where placed; `Data_Model.md` addition and ADR 0009 amended, no new ADR | Yes |
| 2 | Dragging within a document reorders it, same correction | Yes |
| 3 | A drop outside any document does nothing, the card returns | Yes, for slice 2 |
| 4 | Each classification dot also carries a symbol (check, bookmark, cross, hollow, "!"); 20 px on a phone, hit area at least 44 px | Yes |
| 5 | The prototype is a private interactive artifact (one HTML page, made-up data), slice 1 fully, slice 2 in a marked section | Yes |
| 6 | One pattern for states: skeletons while loading; empty with one sentence and the next action; errors inline with "Erneut versuchen"; lost connection as a quiet banner that clears itself | Yes |

## For Thomas

- System font instead of Inter from Google Fonts (GDPR), round 1 Q5.
- Confirmation of the new design before prod, round 1 Q3.
- The concept of slice 2 (moves, history, undo) before prod, round 3 Q1.

## Next

New session: "grill T-86 from `docs/T-86_Grilling.md`" with `grilling` and `domain-modeling` (and `apple-design`);
do the lookup above first, correct round 4, then continue; then prototype, `to-spec`, `to-tickets` in that session.
