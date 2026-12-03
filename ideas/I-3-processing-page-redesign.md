# I-3: Processing page redesign: pages grouped as uploaded, duplicates, classification dot

- **Status:** open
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
  processing; documents view: documents). The colours meaning something else on the page dots is no big deal for
  Andreas.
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
- **Group state:** which states of the processing stage count, and where do "being processed" and "not read yet"
  fall (orange?).
- **Folder view across batches:** the same path uploaded in two batches lands in one folder; in which order, and is
  that visible?
- **Not read yet:** what does the dot show for a page `ocr_page` has not read, or one that failed?
- **Colour alone:** green and red are hard to tell apart for colour-blind users. Does the dot need a letter or
  symbol as well?
- **Click targets:** the dot and the thumbnail (opens the full image) sit on top of each other, so how big is the
  dot on a phone?
- **When a change takes effect:** at once, or with "Apply changes" (data model user actions)? What reruns after it
  (I-2: how corrections are kept)?
- **Size:** the golden upload alone had about 550 files (T-43). Are groups collapsible, and are they paged (T-26)?

## Notes

## Grilling
