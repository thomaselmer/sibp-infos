# T-46: Processing page redesign: pages grouped as uploaded, duplicates, classification dot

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
  with one page shows its page directly. Everything starts collapsed; whether a node is open is not remembered.
  Paging comes with T-26.
- Batch, folder and file nodes show the name, the number of pages and the worst state: green no error, orange
  being processed or not read yet, red failure.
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
- A correction lives as long as the object it was made on: re-reading the page keeps it; a rerun or removing the
  page ends it.
- Each change and each apply writes one `EVENT`, as a record of the user action; it does not drive the rework.
- Anyone with access to the project may change it; roles and views per tenant come later.

**Left out:** changing many pages at once, "shown with the reason", the duplicates area, the stage bar, the
folders-only toggle, and what a correction means for the golden dataset (open in I-2).

**Done:** tests at the seams (change, going back, apply, surviving a re-read), then Andreas reviews it on dev with
the golden Akt. Thomas confirms the correction workflow before prod.

**Docs to update when built:** `docs/Data_Model.md`: "Change page classification" also invalidates the embedding;
the page keeps the user's classification beside the app's.
