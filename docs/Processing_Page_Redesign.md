# T-46: Processing page redesign: pages grouped as uploaded, duplicates, classification dot

Status: ticketed — grilled (docs/Processing_Page_Redesign.md, Andreas 2026-12-08)

- **Status:** Promoted from I-3 on 2026-12-03
- **Raised by:** Andreas, 2026-12-03
- **Related:** I-2 (UI for user actions first, corrections as known values), T-26 (paged, collapsible groups),
  T-25 (duplicate checks), `docs/Data_Model.md` (user actions on the job pool)

## Idea
Andreas, 2026-12-03, to reflect on and challenge later:
- **Grouping of pages by batch and folder**, as they were uploaded.
- **A toggle between two views** (to resolve the clash with T-26):
  - on: per batch, with the folder structure inside each batch;
  - off: one view with only the folder structure, across all batches.
- **Each collapsed group shows the worst state inside it:** green when there is no error, orange when an upload is
  pending, red on a failure.
  The state is per view: each view shows only the results of its own stage (upload page: upload; processing page:
  processing; documents view: documents). On the processing page "being processed" and "not read yet" are orange
  (Andreas, 2026-12-03). The colours meaning something else on the page dots is no big deal for
  Andreas.
- **A stage bar on top** (Andreas, 2026-12-03), as in the shared "paragraph82b Mein Betrieb" design, page
  "Verarbeitung und Ablage": each step is a link to that stage's results, and the bar is the estimate from the jobs,
  updating as work gets done. The design's six steps only show the direction; they are not fixed. The steps are
  named in the user's domain, not after job types: work a user gets nothing from (e.g. embedding, or borders, which
  the documents already show) is no step of its own. "Dokumente bilden" covers finding where documents begin and
  end, putting them together and recognising their type (`decide_border`, `assemble_document`, `classify_document`).
- **Above that, a separate area that shows duplicates.**
- **Each thumbnail holds a coloured dot in its upper right corner.** It is clickable and opens the classification
  selection: green `process`, yellow `keep`, red `discard`.
- **A changed classification is marked**: when the user changes it, the dot shows that. Not necessarily an `!`:
  anything that fits and says the user did something, e.g. a small user icon.

## Current state
Checked in the source, submodule `8090ab3`:
- The "Verarbeitung" page shows all pages as one flat grid of previews, without paging and without groups.
- The order is the Akt order (`PAGE.sequence`). Batches come first, then files by relative path in natural order,
  then the page order within the file.
- Each thumbnail shows the file name and "S. n", and a click opens the full image. There is no classification and
  no correction action. The API has no endpoint for corrections.
- No duplicates exist yet: the duplicate checks are T-25, not built.

- **Stage bar, design and app today:**
  - The design shows six steps: Seiten aufbereiten, Texterkennung (OCR), Dokumente bilden, Dokumentart erkennen und
    ablegen, Auflagen erkennen, Abgleich mit dem Onboarding. Each is done, running or waiting. Its bar moves by
    step (step n of 6), and the time left is pages left at a fixed rate. The steps are not links.
  - The app shows one row per job type (done of total, failed, a bar each, a dev-only reset); no time estimate
    was found.

## Open questions
- **Duplicates area:** which duplicates does it show (files, pages, documents), and what does the user do there?
  In the concept (D02) the system decides and the user undoes. It has nothing to show until T-25 or an earlier,
  simpler check exists.
- **T-26:** it plans pages grouped by classification on this page (`docs/Previews_and_Paging.md`). Andreas leans
  against it: grouped by classification, the context of the upload is lost, and a single page on its own is hard to
  decide on. To settle: does T-26's grouping change to batch and folder, and does classification become a filter?
- **Grouping later:** once documents exist (T-22), are pages shown by folder, by document, or both?
- **Changed mark:** is it per page, and does it show only that the user changed it, or also the original answer?
  Can the user undo it back to the app's answer?
- **Folder view across batches:** the same path uploaded in two batches lands in one folder; in which order, and is
  that visible?
- **Not read yet:** what does the dot show for a page `ocr_page` has not read, or one that failed?
- **Colour alone:** green and red are hard to tell apart for colour-blind users. Does the dot need a letter or
  symbol as well?
- **Click targets:** the dot and the thumbnail (opens the full image) sit on top of each other, so how big is the
  dot on a phone?
- **When a change takes effect:** at once, or with "Apply changes" (data model user actions)? What reruns after it
  (I-2: how corrections are kept)?
- **Stage bar:** which steps does the user see, in their words? What does a step link to before its stage is
  built? What is the estimate based on: the amount of work left, or the time per piece measured so far?
- **Size:** the golden upload alone had about 550 files (T-43). Are groups collapsible, and are they paged (T-26)?

## Notes
- 2026-12-03, later ideas from the grilling: change the classification of a whole folder or file at once; show
  "relevant, not evaluated" pages with their reason (concept V03).

## Grilling
2026-12-03, Andreas. First slice: the user changes a page's classification on the processing page.

**What the user sees**
- The processing page shows a file-explorer tree instead of the flat grid: batch, folders, files, pages; a file
  with one page shows its page directly; a folder's one-page files share one grid of thumbnails (2026-12-07, so a
  folder of photos fills the width). Everything starts collapsed; whether a node is open is not remembered.
  Paging comes with T-26.
- Batch, folder and file nodes show the name, the number of pages and the worst state: green no error, orange
  being processed or not read yet, red failure. A node above pages the user changed also shows the user mark with
  the number of those pages; the state colours keep their meaning (Andreas, 2026-12-07, after testing on dev).
- An open file shows its pages as a grid of thumbnails. Each has a dot in its upper right corner: green
  "Aktenseite", yellow "Relevant, nicht ausgewertet", red "Irrelevant" (concept V03); grey hollow for not read yet,
  grey with a warning sign for failed, neither clickable.
- A click on a coloured dot opens the selection; the app's answer is marked "Vorschlag". A changed page shows a
  user mark; its look is settled when Andreas reviews the built page.
- Hover and screen readers give the class, who set it and the app's suggestion.
- Everything above the grid stays as it is: progress rows, failure notice, dev reset. The tree refreshes on its own
  while pages are read; only open nodes load their pages.

**What a change does**
- Saved at once; the dot shows it straight away, a waiting change looks no different.
- The app's answer is kept. Choosing "Vorschlag" removes the change and the mark.
- "Änderungen anwenden (n)" at the top, shown only while changes wait. Apply invalidates the work that depends on
  the changed pages and puts it back into the job pool: today their embedding, later their documents and what is
  built on them. "Verarbeitung starten" also applies waiting changes.
- A correction lives as long as the object it was made on: re-reading the page keeps it; a rerun, a reset of the
  stage it corrects (or an earlier one) or removing the page ends it. Nothing is dropped silently: a reset's
  confirmation names the stages whose results and user corrections it removes.
- Each change and each apply writes one `EVENT`, as a record of the user action; it does not drive the rework.
- Anyone with access to the project may change it; roles and views per tenant come later.

**Left out:** changing many pages at once, "shown with the reason", the duplicates area, the stage bar, the
folders-only toggle, and what a correction means for the golden dataset (open in I-2).

**Done:** tests at the seams (change, going back, apply, surviving a re-read), then Andreas reviews it on dev with
the golden Akt. Thomas confirms the correction workflow before prod.

**Docs to update when built:** `docs/Data_Model.md`: "Change page classification" also invalidates the embedding;
the page keeps the user's classification beside the app's.

## Spec: first slice, the user changes a page's classification
Written 2026-12-03 from the grilling above; seams confirmed by Andreas.

### Problem Statement
After reading, every page has a classification (Aktenseite, relevant but not evaluated, irrelevant) that decides
what happens with it next. The app gets some of them wrong: in the golden Akt, plans read as Aktenseite and
irrelevant pages read as Aktenseite. The user can see the pages on the processing page, but only as one flat grid
without their classification and without the context of where they were uploaded, and cannot correct anything.
A wrong classification then travels on: pages to evaluate go missing, irrelevant pages get processed.

### Solution
The processing page shows the uploaded Akt as a file-explorer tree (batch, folders, files, pages), each node with
its state. Every page carries a coloured dot for its classification; a click on it lets the user choose another
one, with the app's own answer marked "Vorschlag". A changed page shows a user mark. Changes are saved at once and
take effect on "Änderungen anwenden", which puts the work depending on the changed pages back into the job pool.
A user's classification survives the app reading the page again.

### User Stories
1. As a user, I want the pages of my Akt shown in the batches and folders I uploaded them in, so that I see each
   page in its context.
2. As a user, I want the tree to open like a file explorer (batch, folders, files, pages), so that I find my way
   around as on my own computer.
3. As a user, I want every node to start collapsed, so that a large Akt is not one endless page.
4. As a user, I want a file with only one page (a photo) to show its page directly, so that I do not open an extra
   level for nothing.
5. As a user, I want files uploaded without a folder to sit directly in their batch, so that nothing is hidden.
6. As a user, I want folders and files in the natural order of their names (`Teil 2` before `Teil 10`), so that the
   tree matches the order of the Akt.
7. As a user, I want each batch, folder and file to show its name and its number of pages, so that I can judge its
   size before opening it.
8. As a user, I want each batch, folder and file to show its worst state in colour (green no error, orange being
   processed or not read yet, red failure), so that I see where something went wrong without opening everything.
9. As a user, I want the pages of an opened file as a grid of thumbnails, so that I recognise them at a glance.
10. As a user, I want a click on a thumbnail to keep opening the full image, so that I can read the page.
11. As a user, I want a coloured dot in the upper right corner of every thumbnail (green Aktenseite, yellow
    relevant but not evaluated, red irrelevant), so that I see how the app classified each page.
12. As a user, I want a page that has not been read yet to show a grey hollow dot, so that I know there is no
    answer yet.
13. As a user, I want a page whose reading failed to show a grey dot with a warning sign, so that I can tell it
    apart from pages not read yet.
14. As a user, I want the dots of pages without an answer not to be clickable, so that I do not classify a page
    the app has not seen.
15. As a user, I want a click on a coloured dot to open the selection of the three classes, so that I can correct
    a wrong one.
16. As a user, I want the selection to use the words of the concept ("Aktenseite", "Relevant, nicht ausgewertet",
    "Irrelevant"), so that the labels say what happens with the page.
17. As a user, I want the app's own answer marked "Vorschlag" in the selection, so that I see what I am overriding.
18. As a user, I want my choice saved at once and the dot showing it straight away, so that I can go through many
    pages quickly.
19. As a user, I want a page I changed to show a user mark on its dot, so that I see which pages I decided.
20. As a user, I want choosing "Vorschlag" to remove my change and its mark, so that I can undo a mistake.
21. As a user, I want the dot's tooltip (and a screen reader) to say the class, who set it and the app's
    suggestion, so that the colour is not the only information.
22. As a user, I want "Änderungen anwenden (n)" at the top of the page while changes are waiting, so that I know
    my changes are not yet in effect and how many there are.
23. As a user, I want the button to disappear when nothing is waiting, so that the page stays calm.
24. As a user, I want "Änderungen anwenden" to rerun only what my changes affect, so that I do not wait for or pay
    for a whole new run.
25. As a user, I want "Verarbeitung starten" to apply waiting changes as well, so that I do not have to remember
    both buttons.
26. As a user, I want a page I changed to keep my classification when the app reads it again (e.g. after turning
    it), so that my decision is not silently overwritten.
27. As a user, I want my changes to go when I remove the page, reset a stage or start everything anew, so that a
    fresh start is really fresh.
28. As a user, I want a reset to tell me beforehand which stages lose their results and my corrections, so that no
    data of mine is dropped silently.
29. As a user, I want the tree's states and dots to update on their own while pages are read, so that I can watch
    the progress without reloading.
30. As a user, I want only opened nodes to load their pages, so that the page stays fast with a large Akt.
31. As a user, I want the progress rows, the failure notice and the existing controls above the tree to stay as
    they are, so that nothing I rely on disappears.
32. As a user, I want the tree, the dots and the selection to work on a phone, so that I can check pages on the go.
33. As anyone with access to the project, I want to be able to change classifications, so that the work can be
    shared (roles come later).
34. As the operator, I want each change and each apply recorded as a user event, so that it is traceable who
    changed what and when.

### Implementation Decisions
- **Two classifications per page:** the app's answer stays where it is (set by reading); a new nullable user
  classification sits beside it. The **effective classification** is the user's if set, else the app's. Every
  place that decides by classification (today: which pages are embedded) uses the effective one.
- **Setting a classification:** one API action per page sets the user classification. Setting it to the app's own
  answer clears it (no correction, no mark). Pages without an app answer (not read yet, failed) are refused.
- **Waiting changes:** a change marks the page as waiting to be applied (until the next apply); the count of
  waiting pages is part of the processing status, so the button shows it and updates with the status stream.
- **Apply:** a new user action records the user event `apply_changes`. The engine picks it up like `start_run`;
  its handler, for the waiting pages, removes the embedding of pages no longer to be embedded, queues embedding for
  pages now to be embedded that have none, and clears the waiting marks. Later slices add the pages' documents to
  this handler. The `start_run` handler applies waiting changes first.
- **Re-reading** one page writes only the app's answer; the user classification stays.
- **Resets work by stage:** resetting a stage removes its results, the results of every later stage, and the user
  corrections of all of them. Resetting reading therefore also removes user classifications. Nothing is dropped
  silently: the confirmation names the affected stages and says that results and user corrections in them are
  removed, e.g. "Ergebnisse und Ihre Korrekturen von: Lesen, Einbetten" (Andreas, 2026-12-03). The same holds for
  the rerun ("Alles neu") when it is built.
- **Events:** each change records `page_classification_changed` (page, from, to; the user), each apply
  `apply_changes`. Records only; the rework is driven by the apply event alone.
- **Tree data:** one API call returns batches, folders (from the files' relative paths,
  natural order as in the batch order), files, each with name, page count and worst state. Single-page files also
  carry their page's preview metadata, avoiding one request per file (Andreas, 2026-12-06). A second call returns
  the pages of one file (id, index, preview version, app classification, user classification, reading state).
  The flat page list is replaced by these two.
- **Node state:** red if any file or page below has a failed last job, orange if any is waiting, running or not
  read yet, green otherwise; computed by the API in few queries per tree, not per node.
- **Frontend:** the processing page replaces the flat grid with the tree; nodes start collapsed, open state is not
  remembered; an opened file loads its pages; the status stream refreshes the tree's states and the button count.
  The dot is its own control on the thumbnail, separate from the link to the full image.
- **Data model:** "Change page classification" invalidates the page's embedding (and later its document); PAGE gets
  the user classification and the waiting mark. `docs/Data_Model.md` and its HTML history are updated with it.

### Testing Decisions
- Good tests check behaviour seen from outside (API responses, queued jobs, what the user sees), not internals.
- **Backend, through the API with the engine running**, like the existing embedding tests: change a page; go back
  to "Vorschlag"; refuse a page without an answer; tree and page data with states and both classifications; apply
  queues embedding for pages changed to Aktenseite and removes it for pages changed away; start run applies waiting
  changes; a re-read keeps the user classification; a reset of reading removes it; events recorded. Prior art: the integration tests for
  embedding, batches and the end-to-end job pool.
- **Frontend, component tests of the processing page** with the API mocked: tree starts collapsed and opens; node
  names, counts and state colours; dots in all five looks; selection with "Vorschlag"; user mark and tooltip; the
  button with its count, shown only while changes wait; the reset confirmation names the affected stages and
  corrections. Prior art: the existing processing page tests.
- No new end-to-end test; Andreas reviews the slice on dev with the golden Akt.

### Out of Scope
Changing many pages at once; showing "relevant, not evaluated" pages with their reason; the duplicates area; the
stage bar; the folders-only toggle; paging (T-26); roles and views per tenant; what a correction means for the
golden dataset (I-2); learning from corrections; the rerun ("Alles neu") itself.

### Further Notes
- Thomas confirms the correction workflow (it is part of his concept) before this reaches prod.
- The look of the user mark is settled when Andreas reviews the built page.

## Tickets
From the spec above, 2026-12-03, approved by Andreas. Entries in `TASKS.md`; T-50 and T-51 can run in parallel.

### T-47: Explorer tree for the pages
**What to build:** the processing page shows the Akt as a file-explorer tree (batch, folders, files, pages) instead
of the flat grid. Batch, folder and file nodes show name, page count and worst state; everything starts collapsed;
the tree refreshes on its own while pages are read; an opened file loads its thumbnails; a click on a thumbnail
still opens the full image.

**Blocked by:** None (can start immediately).

- [ ] Batches in order; folders from the files' relative paths, nested, in natural order; files without a folder
      directly in their batch; a file with one page shows its page directly.
- [ ] Node state: red if any file or page below has a failed last job, orange if any is waiting, running or not read
      yet, green otherwise; computed for the whole tree in a few queries, not per node.
- [ ] One API call returns the tree and single-page preview metadata; another returns the pages of one file. The flat page list goes.
- [ ] All nodes start collapsed; open state is not remembered; multi-page files load pages when opened.
- [ ] States refresh with the status stream; progress rows, failure notice and dev reset above stay as they are.
- [ ] Works at phone width.
- [ ] Backend tests through the API; component tests of the processing page.

### T-48: Classification dot, read only
**What to build:** every thumbnail shows the app's classification as a dot in its upper right corner.

**Blocked by:** T-47.

- [ ] Green "Aktenseite", yellow "Relevant, nicht ausgewertet", red "Irrelevant"; grey hollow for not read yet;
      grey with a warning sign for failed.
- [ ] Tooltip and accessible label give the class.
- [ ] The pages of a file carry the app classification and the reading state.
- [ ] The dot is a control of its own, separate from the link to the full image; nothing can be changed yet.
- [ ] Component tests for all five looks.

### T-49: Change a page's classification
**What to build:** the user corrects a page's classification from its dot; the app's answer stays visible as
"Vorschlag".

**Blocked by:** T-48.

- [ ] A click on a coloured dot opens the selection of the three classes; the app's answer is marked "Vorschlag".
- [ ] The choice is saved at once beside the app's answer and marks the page as waiting to be applied; the dot
      shows the new class and the user mark straight away.
- [ ] Choosing "Vorschlag" removes the user classification and the mark.
- [ ] Pages not read yet or failed are refused (and their dots are not clickable).
- [ ] Tooltip: class, who set it, the app's suggestion.
- [ ] Each change records the event `page_classification_changed` (page, from, to; user).
- [ ] Re-reading a page writes only the app's answer; the user classification stays.
- [ ] Anyone with access to the project may change it.
- [ ] `docs/Data_Model.md` (and its HTML history): PAGE gets the user classification and the waiting mark.
- [ ] Backend tests through the API; component tests for selection, mark and tooltip.

### T-50: Apply changes
**What to build:** "Änderungen anwenden (n)" puts the work that depends on the changed pages back into the job pool.

**Blocked by:** T-49.

- [ ] The processing status carries the number of waiting pages; the button shows it at the top of the page and
      only while changes wait.
- [ ] Pressing it records the user event `apply_changes`; the engine's handler removes the embedding of waiting
      pages no longer to be embedded, queues embedding for waiting pages now to be embedded without one, and clears
      the waiting marks.
- [ ] Everything that decides by classification (today: embedding, also at start run) uses the effective
      classification: the user's if set, else the app's.
- [ ] "Verarbeitung starten" applies waiting changes first.
- [ ] `docs/Data_Model.md`: "Change page classification" also invalidates the page's embedding (later its document).
- [ ] Backend tests through the API with the engine running, like the embedding tests; component test of the
      button.

### T-51: Resets remove corrections, with a notice
**What to build:** resetting a stage also removes the user corrections of that stage and every later one, and the
user is told beforehand.

**Blocked by:** T-49.

- [ ] Resetting reading (or an earlier stage) removes user classifications and their waiting marks.
- [ ] The reset confirmation names the affected stages and says that their results and the user's corrections are
      removed, e.g. "Ergebnisse und Ihre Korrekturen von: Lesen, Einbetten".
- [ ] Backend test through the API; component test of the confirmation.
