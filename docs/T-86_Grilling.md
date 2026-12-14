# T-86 grilling: redesign of the upload page and the "Dokumente" view

Status: grilling in progress, rounds 1–3 answered, round 4 asked and open. Not grilled yet.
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

## Round 4 (asked, not answered)

Asked before the lookup was done; re-check each against the documents before asking again.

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
