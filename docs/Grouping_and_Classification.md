# From read pages to classified documents (T-18)

Grilling sources: `T-56_Review_Grilling.md`

Draft, 2026-11-25. Plan for the job types after `ocr_page` up to `classify_document`. Decisions are taken one at a
time with Andreas; proposals not yet decided are marked **Suggestion**.

## Already fixed
- Job types, their inputs, outputs, preconditions and follow-ups: `Data_Model.md`, "Job types".
- `ocr_page` records what is on a page; grouping and classification interpret it and make no calls of their own on
  the page image (data model v39).
- `find_sections` runs before the type is known: a root section over the whole document, then all candidate section
  types beneath it; what was found goes into `DOCUMENT_FEATURES` (Andreas, 2026-11-17).
- The tier limit applies from grouping on: only pages up to the last document border within planned pages + margin
  go further (`Architecture.md`, section 7).
- `decide_border`, `assemble_document`: code, no model. `find_sections`, `classify_document`: text model.
  `embed_page`: embedding model (`Architecture.md`, section 6).
- Quality is measured per stage on the golden dataset, each stage on the golden inputs of the stage before
  (`Architecture.md`, section 11): borders, documents matched exactly, document type.

## Direction: decisions replaceable by a trained model
Andreas, 2026-11-25: the border decision and the document classification may later be replaced by a neural network
or a similar trained model. Both take many input features and produce one output. Consequences for this plan
(Suggestion):
- **One seam per decision:** `decide_border` and the type decision in `classify_document` each call one function
  with a fixed, typed input (the features of the window or of the document) and a fixed output (decision, score,
  explanation). The rule scoring is the first implementation behind it; a trained model is a second one, chosen in
  configuration like the model per job type.
- **Inputs stay stored:** `PAGE_FEATURES` and `DOCUMENT_FEATURES` are kept per page and per document, so every
  decision can be recomputed and the features serve as training data. Signals are kept rather than dropped.
- **Labels:** the golden dataset gives labelled borders and types; user corrections (move page, split, join, change
  type, recorded as `EVENT`) are further labels later.
- **Explanation is optional:** `border_rules` is what the rule scoring reports; a trained model may leave it empty.
  `border_score` stays a 0–1 confidence for both.

## Decided (Andreas, 2026-11-25)

### Models and page features
- **Embedding model:** `text-embedding-3-small`, 1536 dimensions, as in the prototype; named in `job_models` like the
  other job types. Not chosen: `text-embedding-3-large` (3072 dimensions, about 6× the cost, twice the storage). The
  vector size is fixed per column; a switch means re-embedding.
- **`title_*` features:** `ocr_page` reads all 11 on every page in its existing call, with the prototype's field
  descriptions (`DocumentTypeFeatures`); the 6 columns missing in the code are added. Why: every page gets the same
  complete features, which a trained model needs, and no candidate filter can miss a title page; costs more output
  tokens per page. Not chosen: a second vision call for title-page candidates only, as in the prototype
  (`node_reevaluate_titlepage`); dropping the features. Consequence: `ocr_page` runs again on pages already read.
- **Authority or not per page:** derived from `document_type_hint` (verhandlungsschrift, bescheid,
  verhandlungsschrift_mit_bescheid, sonstiges_behoerdendokument = authority); no new column. Replaces the
  prototype's per-page `is_gov_doc` in the border rule "document class changes" and in the authority/other split.
  Not chosen: `title_authority` (only the header, so continuation pages would look like another class); a new flag.

### Pages in grouping
- **`discard` pages** belong to no document; the border is decided across them. A skipped `discard` page between two
  neighbours is a weak input "separator between": it may be an intended separator or just a bad photo, so its
  weight is set by the golden runs and it never makes a border on its own.
- **`keep` pages** (plans, plant photos) form documents of their own and stay in the window as real neighbours (the
  rule "construction plan block ends" needs them). A run of `keep` pages is one document, split further only where
  the border rules find a border; the prototype rule "a plan never starts a document" is dropped.
- **A change between `process` and `keep`** (`discard` pages skipped) is a fixed border, set before any rule
  scoring, so a document stays a contiguous stretch. Known weak cases, left to the golden runs: a blank page inside
  a plan set; a plan in the middle of a Bescheid (splits it; the user joins the parts).
- **Tier limit** counts every page in upload order, whatever its classification, as `ocr_page` already does.

### Attachments
- **One parent link:** `DOCUMENT.attached_to_document_id` (nullable) points to the main document; a main document has
  many attachments, attachments of attachments are allowed. For now; a link table only if a real case needs it.
- **Duplicates:** a document found to be a duplicate stays a document, keeps its own parent link and gets
  `duplicate_of_document_id` (new) pointing to its original. It is not processed further; its content is reached
  through the original, and the link to its main document keeps the information where the copy was filed.
- **Slice 3 links simply:** `assemble_document` attaches each `keep` document to the `process` document right before
  it. This can pick the wrong parent (e.g. a plan behind a Beilage of the main document); the user re-links until
  `link_attachments` exists.
- **`link_attachments` later:** its own slice after `classify_document`; it implements the idea I-1 (attachment hints
  such as "Anlage", "Beilage", an email's attachment list) and also links `process` documents. Input:
  `ideas/I-1-attachment-detection.md`.
- **Prototype rule "attachment: same reference, own first page" (−6) dropped:** it keeps attachments inside their
  main document, against attachments as documents of their own. Open: the whole attachment handling needs further
  clarification with test data, including what it affects downstream (sections, key infos, matching).

### Order and grouping unit
- **Upload redesign, separate task (T-19), before slice 2:** folder upload, and every file keeps its path within the
  upload in `FILE.relative_path` (new, nullable, confidential like `original_name`). Today only files can be
  dropped or picked and only the bare name is stored, so folder uploads lose their order.
- **Grouping unit = batch of one "Verarbeitung starten":** on each press, every ready file without a batch gets the
  next `FILE.batch` (new, integer per project). Grouping runs only within a batch: its first page is a fixed border,
  and its last page closes its last document once all its pages are read. Several uploads before one press form one
  batch; files uploaded during a run wait for the next press. A later batch never joins an older document.
- **Order within a batch:** the api sorts all files of the batch naturally by relative path (folder by folder, then
  file name, numbers compared as numbers); files without a path by name; upload time breaks ties. The result goes
  into `FILE.upload_position`; the browser's order no longer matters. `ocr_page`'s reading order and the tier limit
  follow it.
- **Tier limit:** pages beyond it stay in their batch; after a move to a larger tier, the next press continues the
  batch from the cut.
- **Folder change** between neighbours is a weak input, like the separator. In the golden dataset the subfolder is
  the document label, so every quality run reports border quality with and without this input; the run without it
  is the real grouping quality.
- **Upload into a document:** a user can upload files into an existing document and decides where in the document
  the pages go. These files get no batch and skip grouping; each page runs the steps it needs (`ingest_file`,
  `ocr_page`, `embed_page`, …), and the page and its document are invalidated as far as the page influences them. A
  new row in the user-action table. This is also how a page that was missing or misfiled in an earlier upload gets
  into its older document; an automatic suggestion (a note such as "same reference number, missing page 3") may come
  later.
- **`PAGE.sequence`** (new; revises v17): the page's place in the original Akt (concept A02). Set from the batch
  order, never changed by moving pages; a page uploaded into a document gets the sequence of the place the user chose
  (sparse numbering, so no renumbering). `PAGE.position` stays the place within the document and changes with moves.
  The Akt can always be shown in the order it was photographed, and pages misfiled in the original stay visible.
  Documents are listed in Akt order, by the sequence of their first page.

## Job types in scope
| Job type | Builds on | Existing task |
|---|---|---|
| `embed_page` | `ocr_page` | part of T-15 |
| `decide_border` (with the tier limit) | `ocr_page`, T-19 | T-17 |
| `assemble_document` | `decide_border` | – |
| `find_sections` | `assemble_document` | – |
| `classify_document` | `find_sections` | – |
| `check_reference_numbers` | `classify_document` | – |
| `link_attachments` (later) | `classify_document` | – |

Duplicate checks (`check_file_duplicate`, `check_page_duplicate`, `check_document_duplicate`) need the `NOTE` table;
built in slice 6, the duplicate checks follow in slice 7.

## Order (slices)
Each slice is built test-first, ends with a quality run on the golden dataset and can be reset with the stage reset.

1. **`embed_page` and the `title_*` features:** `PAGE.embedding` (1536), `PAGE.embedding_model`; the 6 missing
   `title_*` columns and their fields in `ocr_page`. Independent of the order.
2. **T-19 upload redesign** (separate task): folder upload, `relative_path`, `batch`, `sequence`, order within a
   batch.
3. **`decide_border` + tier limit:** the prototype's boundary rules (`document_creation/logic/utils.py`; threshold 7)
   as pure functions behind the decision seam, adapted as decided above (fixed borders at batch starts and
   process/keep changes; `discard` skipped; new inputs separator and folder change; attachment rule dropped). Writes
   `border_before`, `border_score`, `border_rules`. Measured: borders right, with and without the folder input.
4. **`assemble_document`:** `DOCUMENT` rows, `PAGE.document_id`, `PAGE.position`, simple attachment links. Measured:
   documents matched exactly, too many joined or split. The "Dokumente" view shows them.

   Slices 3 and 4 are built as one slice, "Dokumente bilden", with its view and correction actions (Andreas,
   2026-12-07, T-21); "upload into a document" moves to a task of its own. See "Grilling: slice Dokumente bilden".
5. **`find_sections`:** `DOCUMENT_SECTION` (root + found sections), `DOCUMENT_FEATURES`. Prototype prompt with
   `[L<n>]` line markers kept as it is.
6. **`classify_document` + `check_reference_numbers`:** `document_type`, `short_title`, `stated_date`,
   `REFERENCE_NUMBER`, `NOTE`, `NOTE_TARGET`. Measured: type right, confusions.
7. **Duplicate checks** (T-14, T-15, `check_document_duplicate`), reusing `NOTE`.
8. **`link_attachments`** (later, own plan).

## Changes to carry into the model documents
Collected here, written as one new version each once this plan is agreed.
- **Data model (v42):** `PAGE_FEATURES` + 6 `title_*` columns and `title_*` filled by `ocr_page`; `PAGE.sequence`;
  `FILE.relative_path`, `FILE.batch`; `DOCUMENT.attached_to_document_id`, `DOCUMENT.duplicate_of_document_id`;
  user action "upload into document"; grouping per batch; `discard`/`keep` handling.
- **Architecture:** section 7 says "the only borders known before are file starts" — replace by batch starts and the
  order within a batch; upload of folders; the decision seams for a trained model (section 6).

### Remaining questions (Andreas, 2026-11-25)
- **`border_score`:** distance of the rule points from the threshold, mapped linearly: 0.5 at the threshold, 1.0 at
  a distance of 10 points or more either way. Threshold and cap in `config/<env>.yaml`. The same 0–1 meaning for a
  trained model.
- **Long documents in `find_sections`:** one call per document with the whole line-numbered text (`keep` documents
  excluded) and the prototype prompt; split only when the golden run shows missed or misplaced sections.
- **How `classify_document` decides,** behind the decision seam: `keep` documents take their type from their pages'
  `document_type_hint` (plan, plant photo), no model call; authority documents by a rule combining the sections
  found (`DOCUMENT_FEATURES`, prototype `evaluate_gov_doc_type`) and the first page's `title_*` features (prototype
  `classify_document_type`): Verhandlungsschrift, Bescheid, both, or other authority document; other documents by
  the text model choosing a kind from `document_type_hint`, with `short_title` and `stated_date` in the same call.
  Reference numbers from the pages' `reference_number_raw`, normalized like the prototype (letters and digits, upper
  case).
- **`NOTE`:** built in slice 6 with `check_reference_numbers`, its first user. The duplicate checks (T-14, T-15,
  `check_document_duplicate`) follow as their own slice after it and reuse `NOTE`, `NOTE_TARGET` and
  `duplicate_of_document_id`.
- **Frontend:** a "Dokumente" view grows with the slices: from slice 4 documents in Akt order (`sequence`) with page
  previews (T-13) and their `keep` attachments nested, low-`border_score` borders marked; slice 6 adds type, short
  title and date. "Upload into document" starts from a document there.

- **Done and tasks:** T-18 (planning) is done when this plan has no open questions, data model v42 and the
  architecture update are written and approved, and every slice is an open task (slice 1 T-20, slice 2 T-19,
  slice 3 T-21, slice 4 T-22, slice 5 T-23, slice 6 T-24, slice 7 T-25; T-14, T-15, T-17 absorbed). A slice task is
  done when its slice runs on the golden dataset and the quality run reports its measures; targets are set after the
  first run.

No open questions remain.

## Grilling: slice Dokumente bilden (T-21)
2026-12-07, Andreas. Slices 3 and 4 as one vertical slice: borders, documents, their view and the border
corrections, without the document type. Why: borders alone show the user nothing and cannot be corrected; the
corrections (split, join) need documents (I-2: each step built completely, with its UI and correction actions).

**Engine**
- `decide_border` keeps the decision seam decided above: features of the window in; decision, score and rules out.
  The prototype's rules and weights (threshold 7) are the first implementation; weights, threshold and the score cap
  go into `config/<env>.yaml`. The stability analysis of the concept (V04) comes later, as its own step.
- **PDFs may hold several documents** (Andreas): a PDF's first and last page are fixed borders, the borders inside
  it are decided by the rules, and "same PDF file" is a weak input. Deviation from the concept (V04, A03: "Sammel-PDFs
  bleiben automatisch ein Dokument"), to be confirmed by Thomas.
- The other fixed borders stay: batch start, change between `process` and `keep` (`discard` skipped). Weak inputs:
  skipped `discard` page, folder change, same PDF file.
- `assemble_document` builds the documents of a stretch and attaches each `keep` document to the `process` document
  before it. The tier cut is part of the slice: a document that crosses the limit does not go on.

**What the user sees**
- The processing page tree (T-47) gets a switch: "Upload" (batch, folders, files, pages) and "Dokumente" (batch,
  documents in Akt order, pages; `keep` attachments nested under their main document). "Dokumente" is the default
  once documents exist.
- Same behaviour as the tree: collapsed at the start, only opened documents load their pages, states refresh with
  the status stream, works at phone width. A document node shows its page count, worst state and a mark when one of
  its borders is unsure.
- Each batch ends with "Ohne Dokument": its pages without a document, each with its reason: irrelevant
  (`discard`), not read yet, failed, not grouped yet, beyond the tier ("über dem Tarif", no count, so the margin
  stays silent). A `discard` page is taken back through its dot (T-49).
- The look of the split and join controls and of the unsure mark is settled when Andreas reviews the built page. Unsure mark settled 2026-12-14: a plaque on the border between two documents, `Unsure_Border_Plaque.md`.

**Corrections**
- "Hier trennen" on a page (a new document starts here) and "Mit vorigem zusammenführen" on a document. Both change
  one border, so a document stays a stretch in Akt order.
- Allowed across a PDF start or end and a folder change; refused, with a short reason, at a batch start and at a
  change between `process` and `keep` (there the user changes the page's classification).
- Same model as T-46: saved at once and shown straight away, marked as waiting; the app's border stays beside it as
  "Vorschlag", choosing it removes the correction; "Änderungen anwenden" re-assembles the affected stretches; a
  re-run of `decide_border` writes only the app's border; a reset of grouping or an earlier stage keeps the
  correction and its confirmation says so (ADR-paragraph-82b-0009, amended 2026-12-07; was: removed, as in T-51).
- Applying a changed classification (T-50) also re-runs `decide_border` for every border whose window holds a
  changed page and re-assembles what changed; user borders stay; one whose page became `discard` lapses, with a
  notice.

**Measured** in `golden_compare` (T-45), extended where it lives now; where golden tools live is open in I-2. Each
golden document (subfolder) is right (same pages in one document), split, or joined (with pages of another). Counted
twice, with and without the folder-change input; Bescheide also on their own. Targets are set after the first run.

**Left out:** upload into a document (own task); moving and reordering pages, taking a page out, documents from free
pages, re-linking attachments; the document type (T-24); learning weights and the stability analysis.

**Done:** tests at the seams, Andreas reviews it on dev with the golden Akt, and one comparison run gives the
baseline. Thomas confirms the PDF deviation and the correction workflow before prod.

## Spec: slice Dokumente bilden (T-21)
Written 2026-12-07 from the grilling above; seams confirmed by Andreas.

### Problem Statement
After the pages are read, the user still sees only pages: by batch, folder and file. A Prüfer thinks in documents
(a Bescheid, a Verhandlungsschrift, a plan set), and every later step (sections, type, Auflagen) works on documents.
Today nothing decides where one document ends and the next begins, so there are no documents to look at and nothing
to correct; a photo series of several documents or a PDF scanned from a whole folder stays one undivided stream.

### Solution
The app decides, page by page, where a new document begins and builds the documents of every batch. On the
processing page the user switches to "Dokumente" and sees the Akt as documents in the order it was photographed,
with plans and plant photos nested under the document they belong to, unsure borders marked, and the pages without
a document listed with their reason. Where the app drew a border wrongly, the user splits a document at a page or
joins it with the one before; the app's border stays visible as "Vorschlag". "Änderungen anwenden" rebuilds the
affected documents. The quality of the borders is measured against the golden dataset.

### User Stories
1. As a user, I want the app to group my read pages into documents on its own, so that I do not sort hundreds of
   photos by hand.
2. As a user, I want documents to form within each batch only, so that a later upload never changes an older
   document.
3. As a user, I want a document never to mix pages that are evaluated with plans or plant photos, so that plans
   stay apart from Bescheide.
4. As a user, I want a PDF that holds several documents to be split by the app, so that a folder scanned into one
   PDF becomes its documents.
5. As a user, I want a photo series never to continue a PDF document, so that photographed and digital material
   stay apart.
6. As a user, I want irrelevant pages (folder spines, failed shots) to belong to no document, so that they do not
   split or pollute a document.
7. As a user, I want plans and plant photos to form documents of their own, attached to the document before them,
   so that I see them with the document they belong to.
8. As a user, I want to switch the processing page between "Upload" and "Dokumente", so that I see either how I
   uploaded or what the app made of it.
9. As a user, I want "Dokumente" to be shown first once documents exist, so that I land on the result.
10. As a user, I want the documents of a batch in the order of the original Akt, so that I find my way as in the
    paper file.
11. As a user, I want attachments nested under their main document, so that I see what belongs together.
12. As a user, I want each document to show its page count and its worst state, so that I see problems without
    opening it.
13. As a user, I want a mark on a document whose border is unsure, so that I check those first.
14. As a user, I want everything collapsed at the start and only opened documents to load their pages, so that the
    page stays fast with a large Akt.
15. As a user, I want the documents to refresh on their own while processing runs, so that I do not reload.
16. As a user, I want each opened document to show its pages as thumbnails with their classification dots, so that
    I recognise the pages and can still correct a classification.
17. As a user, I want each batch to end with "Ohne Dokument", so that no page is silently lost.
18. As a user, I want every page there to show why it has no document (irrelevant, not read yet, failed, not
    grouped yet, beyond the tier), so that I know what to do about it.
19. As a user, I want pages beyond my tier shown as "über dem Tarif" without a count, so that I know a larger tier
    would process them.
20. As a user, I want to take back an irrelevant page through its dot, so that a page wrongly thrown out returns.
21. As a user, I want to split a document at a page ("Hier trennen"), so that two documents the app joined become
    two.
22. As a user, I want to join a document with the one before ("Mit vorigem zusammenführen"), so that a document the
    app split becomes one.
23. As a user, I want to split and join across a PDF's start or end and across a folder change, so that my
    correction is not blocked by how the material was uploaded.
24. As a user, I want a short reason when a join is not possible (batch start, plan next to an evaluated page), so
    that I know to change the page's classification instead.
25. As a user, I want my correction shown at once and marked as waiting, so that I see it took effect in the view.
26. As a user, I want the app's border kept as "Vorschlag", so that I can go back to it.
27. As a user, I want "Änderungen anwenden (n)" to count my border corrections too, so that I know how many wait.
28. As a user, I want "Änderungen anwenden" to rebuild only the affected documents, so that it is fast.
29. As a user, I want my corrections to survive when the app decides the borders again, so that my work is not
    overwritten.
30. As a user, I want a changed page classification to move the borders it affects when I apply it, so that
    documents follow my correction.
31. As a user, I want a notice when one of my borders lapses because its page became irrelevant, so that nothing is
    dropped silently.
32. As a user, I want the reset confirmation to name the stages it resets and to say that my corrections stay, so
    that I decide knowingly (amended 2026-12-07).
33. As a user, I want the "Dokumente" view to work on a phone, so that I can check on the go.
34. As a user, I want hover and screen readers to give a border's state (app or mine, unsure), so that the view is
    accessible.
35. As a developer, I want the border decision behind one seam with fixed inputs and outputs, so that a trained
    model can replace the rules later.
36. As a developer, I want the weights, the threshold and the score cap in configuration, so that I tune them
    without code changes.
37. As a developer, I want every decision to keep its score and the rules that fired, so that I see why a border
    was drawn.
38. As a developer, I want the golden comparison to report each golden document as right, split or joined, so that
    I see the grouping quality.
39. As a developer, I want the comparison counted with and without the folder input, so that the real quality is
    not hidden by the golden folders.
40. As a developer, I want Bescheide counted on their own, so that I see whether Bescheide stay with their Auflagen.
41. As a Prüfer's office, I want each correction recorded as an event with who made it, so that changes are
    traceable.

### Implementation Decisions
- **Decision seam:** one function takes the features of a window (the pages before and after the border, `discard`
  pages skipped, plus the weak inputs separator between, folder change, same PDF file) and returns the decision, a
  0–1 score and the rules that fired. The prototype's rules, adapted as decided above, are its first implementation;
  the implementation is chosen in configuration. Weights, threshold and score cap in `config/<env>.yaml`.
- **Fixed borders** are set before the rules run: batch start, a PDF's first and last page, a change between
  `process` and `keep`. They are not passed to the seam.
- **`decide_border`** (job type, per pair of neighbouring pages in a batch): runs once `ocr_page` is done for every
  page in its window; writes `border_before`, `border_score`, `border_rules` on the page after the border.
  Re-running it writes only the app's border.
- **`assemble_document`** (job type, per stretch): runs once the borders at both ends are decided (a batch's last page
  counts once all its pages are read); creates `DOCUMENT` rows, sets `PAGE.document_id` and `PAGE.position`, and
  `DOCUMENT.attached_to_document_id` for `keep` documents (the `process` document before them). Only pages up to the
  last border within the tier limit go further; a document crossing it is not assembled.
- **Data model:** new `DOCUMENT` table as in `docs/Data_Model.md` as far as this slice needs it (project, batch,
  attachment link; type fields come with T-24); `PAGE` gets the user's border beside the app's and a waiting mark
  for border changes (the classification waiting mark from T-49 is reused or joined, whichever keeps one count).
  `docs/Data_Model.md` and its HTML history are updated with it, including the PDF deviation.
- **User actions:** "Hier trennen" and "Mit vorigem zusammenführen" set or clear the user's border on one page;
  choosing "Vorschlag" clears it. Refused at a batch start and at a `process`/`keep` change, with a reason. Each
  records an event (`document_split`, `documents_joined`; page, user).
- **Apply:** the `apply_changes` handler (T-50) also re-assembles the stretches whose effective borders changed
  (user border if set, else the app's), and, for pages whose classification changed, re-queues `decide_border` for
  every border whose window holds them, then re-assembles. A user border on a page that became `discard` keeps
  its correction, which applies on its page again once the page is no longer `discard` (amended 2026-12-14, Andreas,
  T-56 review; was: removed). A user split on such a page moves to the next page of the batch that is not
  `discard`, unless that page has a user border of its own, and a notice says where it moved; a user join on such a
  page lapses with a notice. A user join whose spot became a `process`/`keep` change
  lapses the same way, and its notice offers the resolving action of a refused join ("n X zu Y ändern und
  zusammenführen"). A user join whose spot became a batch start lapses the same way, without an action. The notice
  names the kind ("Ihre Trennung", "Ihre Zusammenführung") and the reason (irrelevant page, fixed border), and is
  computed when the request arrives. A border result computed on classifications that changed after its job was
  queued is not saved but decided again, and an assembly whose stretch the current borders no longer make is
  skipped, so a quick second apply cannot leave pages without a document (2026-12-14, T-56 acceptance).
- **Resets:** resetting grouping or an earlier stage removes documents and app borders; user borders are
  corrections and stay, and the documents are rebuilt with them on the next run; the confirmation names the stages
  and says corrections stay (ADR-paragraph-82b-0009; amended 2026-12-07, was: user borders removed).
- **API:** the tree call gets a "Dokumente" shape: batches, documents in Akt order (sequence of their first page)
  with page count, worst state, unsure mark and nested attachments, and per batch the pages without a document with
  their reason; a second call returns the pages of one document. Pages beyond the tier carry only "über dem Tarif".
  The processing status count of waiting changes includes border changes.
- **Frontend:** a switch on the processing page between "Upload" and "Dokumente"; "Dokumente" is the default once
  documents exist; same tree component, thumbnails and dots; split and join controls; the refusal reason; tooltips
  and accessible labels for border state.
- **Measures:** `golden_compare` reports per golden document right, split or joined; counted with and without the
  folder-change input; Bescheide also on their own.

### Testing Decisions
- Good tests check behaviour seen from outside (API responses, queued jobs, what the user sees), not internals.
- **Backend, through the API with the job pool running** and a made-up reader answering features and
  classifications: documents built with fixed borders; a PDF split by the rules; `keep` attachments; "Ohne Dokument"
  with every reason; the tier cut; split, join, "Vorschlag"; refusals at fixed borders; apply re-assembles; user
  borders survive a re-run of `decide_border`; a classification change re-decides borders and a user split on a now
  `discard` page moves to the next page and a user join there or at a new fixed border lapses, each with a notice
  (amended 2026-12-14, T-56 review); a reset keeps corrections; events recorded. Prior art: the integration tests
  for embedding and the processing tree.
- **Border decision on its own:** unit tests of the seam with made-up window features: each rule, the threshold,
  the score mapping from config; no database.
- **Frontend, component tests of the processing page** with the API mocked: the view switch and its default;
  documents nested, collapsed and loading their pages when opened; unsure mark; "Ohne Dokument" with reasons; split
  and join controls, refusal reason, waiting mark and button count; the reset notice. Prior art: the existing
  processing page tests.
- **Golden comparison:** unit tests on made-up folders and documents for right, split, joined, with and without the
  folder input, Bescheide on their own. Prior art: the golden measure tests.
- No new end-to-end test; Andreas reviews the slice on dev with the golden Akt and one comparison run gives the
  baseline.

### Out of Scope
Upload into a document (own task); moving pages between documents, reordering pages, taking a page out, documents
from free pages, re-linking attachments; the document type, short title, date and reference numbers (T-24); notes
for unsure borders (`NOTE`, T-24); learning weights and the stability analysis; where golden tools live (I-2); the
stage bar; paging (T-26).

### Further Notes
- Builds on T-47 to T-51 (tree, dots, classification changes, apply, resets).
- Thomas confirms the PDF deviation (A03) and the correction workflow before prod.
- The look of the split and join controls and of the unsure mark is settled when Andreas reviews the built page. Unsure mark settled 2026-12-14: a plaque on the border between two documents, `Unsure_Border_Plaque.md`.

## Andreas's scenarios
- A Bescheid of four pages comes in a PDF together with its Verhandlungsschrift, and the app makes one document of
  both. I split before the Verhandlungsschrift's first page. Later I mark that page as irrelevant (it is only a cover
  sheet) and apply: the Verhandlungsschrift stays a document of its own, now starting on page 6, and the notice tells
  me that my split moved from page 5 to page 6 because page 5 is irrelevant. When I set the cover sheet back to
  Aktenseite and apply, my split is on page 5 again.
- The app splits a Bescheid before its page with the Auflagen, so I join that page back to the Bescheid. Later,
  while I go through the plans behind it, I set the Auflagen page to Beilage by mistake and apply: the page is
  separate again, and the notice says my join lapsed at a fixed border and offers "1 Beilage zu Aktenseite ändern
  und zusammenführen". One click puts it back as an Aktenseite with my join, and both wait for "Änderungen
  anwenden".

Owned by: T-56

## Tickets: slice Dokumente bilden (T-21)
From the spec above, 2026-12-07, approved by Andreas. Entries in `TASKS.md`. After T-53, T-54, T-55 and T-58 can run
in parallel; after T-55, T-56 and T-57.

### T-52: Documents in the "Dokumente" view (tracer)
**What to build:** the whole path once, with the batch start as the only fixed border: the app decides borders,
builds documents, and the user sees them in a "Dokumente" view on the processing page.

**Prerequisite:** T-47 (built).

**Instruction:** "below 0.7 but make it configurable" (Andreas, 2026-12-07 11:15 CET; scope: unsure-border cutoff; end: session).

- [x] The border decision seam: window features in; decision, 0–1 score and the rules that fired out. The
      prototype's rules (adapted as decided above) are its first implementation, chosen in configuration; weights,
      threshold and score cap in `config/<env>.yaml`.
- [x] `decide_border` per pair of neighbouring pages in a batch, once `ocr_page` is done for its window; writes
      `border_before`, `border_score`, `border_rules`. The batch's first page is a fixed border.
- [x] `assemble_document` per stretch once both borders are decided (a batch's last page counts once all its pages
      are read); `DOCUMENT` rows, `PAGE.document_id`, `PAGE.position`.
- [x] One API call returns batches with their documents in Akt order (page count, worst state, unsure mark); another
      returns the pages of one document.
- [x] A switch on the processing page between "Upload" and "Dokumente"; "Dokumente" is the default once documents
      exist; collapsed at the start, only opened documents load their pages, states refresh with the status stream,
      works at phone width; tooltip and accessible label for the unsure mark.
- [x] `docs/Data_Model.md` (and its HTML history): `DOCUMENT` as far as this slice needs it.
- [x] Unit tests of the seam (each rule, threshold, score mapping); backend tests through the API with the job pool;
      component tests of the view.

### T-53: Fixed borders, weak inputs and attachments
**What to build:** documents follow the fixed borders and weak inputs decided in the grilling, and plans and plant
photos appear nested under the document they belong to.

**Prerequisite:** T-52 (built).

- [ ] Fixed borders: a PDF's first and last page, a change between `process` and `keep` (`discard` pages skipped).
- [ ] Weak inputs to the seam: skipped `discard` page between, folder change, same PDF file.
- [ ] `discard` pages belong to no document; a PDF holding several documents is split by the rules.
- [ ] `keep` documents get `attached_to_document_id` pointing to the `process` document before them and are shown
      nested under it.
- [ ] `docs/Data_Model.md`: the PDF deviation from the concept (A03), marked for Thomas.
- [ ] Backend tests through the API; component test of the nesting.

### T-54: "Ohne Dokument" and the tier cut
**What to build:** no page is silently lost: each batch ends with its pages without a document and the reason, and
a document crossing the tier limit is not built.

**Blocked by:** T-53.

- [ ] Each batch ends with "Ohne Dokument"; each page shows its reason: irrelevant, not read yet, failed, not
      grouped yet, "über dem Tarif".
- [ ] Only pages up to the last border within the tier limit go further; a document crossing it is not assembled.
- [ ] No count of pages beyond the tier is sent (the margin stays silent).
- [ ] A `discard` page there can be taken back through its dot (T-49).
- [ ] Backend tests through the API; component test of the group and its reasons.

### T-55: Split and join with "Vorschlag"
**What to build:** the user corrects a border: splits a document at a page or joins it with the one before; the
app's border stays as "Vorschlag"; "Änderungen anwenden" rebuilds the affected documents.

**Blocked by:** T-53, T-50, T-62.

- [ ] "Hier trennen" on a page and "Mit vorigem zusammenführen" on a document set the user's border beside the
      app's; saved at once, shown straight away with a user mark, marked as waiting.
- [ ] Choosing "Vorschlag" removes the user's border and the mark.
- [ ] Allowed across a PDF's start or end and a folder change; refused with a short reason at a batch start and at a
      change between `process` and `keep`.
- [ ] Each correction records `document_split` or `documents_joined` (page; user).
- [ ] The waiting count of the processing status includes border changes; "Änderungen anwenden" re-assembles the
      stretches whose effective border (the user's if set, else the app's) changed.
- [ ] A re-run of `decide_border` writes only the app's border; the user's stays.
- [ ] Tooltip and accessible label: who set the border, the app's suggestion.
- [ ] The user's border is a correction of kind border (the correction rows of T-62, ADR-paragraph-82b-0009), with
      its waiting mark; `docs/Data_Model.md` and "Split document" and "Join documents" as built (amended
      2026-12-07; was: user border on PAGE).
- [ ] Backend tests through the API with the job pool; component tests of the controls, refusal, mark and count.

### T-56: Classification changes move borders
**What to build:** applying a changed page classification also moves the borders it affects.

**Blocked by:** T-55.

- [ ] "Änderungen anwenden" re-runs `decide_border` for every border whose window holds a page with a changed
      classification and re-assembles what changed.
- [ ] User borders stay; one whose page became `discard` lapses, and a notice names it. (Amended 2026-12-14, T-56
      review: a split there moves to the next page; a join there or at a new fixed border lapses; see "**Apply:**".)
- [ ] Backend tests through the API; component test of the notice.

### T-57: Resets remove documents, corrections stay
**What to build:** resetting grouping or an earlier stage removes documents and app borders; the user's borders are
corrections and stay (ADR-paragraph-82b-0009), and the next run rebuilds the documents with them; the user is told
beforehand. (Amended 2026-12-07; was: user borders removed.)

**Blocked by:** T-55, T-62.

- [ ] A reset of grouping or an earlier stage removes documents and app borders; user borders and their waiting
      marks stay, kept as corrections of kind border (the correction rows of T-62).
- [ ] After the reset, a new run decides app borders again and assembles documents with the user's borders winning.
- [ ] A user border is removed only with its page.
- [ ] The confirmation names the stages and says the user's corrections stay.
- [ ] Backend test through the API; component test of the confirmation.

### T-58 `[side-tool]`: Border measures in the golden comparison
**What to build:** the golden comparison reports how well the app forms documents. It is a side tool: the work is
in `tools/golden` in this repository, not in the source (T-60; amended 2026-12-07).

**Blocked by:** T-53.

- [ ] Each golden document (subfolder) is reported as right (same pages in one document), split, or joined (with
      pages of another); T-60's compare already counts these per document and is extended, not duplicated.
- [ ] Counted twice: with and without the folder-change input; Bescheide also on their own.
- [ ] The application's documents come from the project export (T-65, read by `tools/golden` since T-66);
      measured are the app's borders (the suggestion), never the user's.
- [ ] Unit tests on made-up folders and documents in `tools/golden`; nothing in the source.
