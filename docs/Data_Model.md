# paragraph82b — Data Model

Status: **draft** · current version **v55** · 2026-12-17

Final result only: this file shows the current model. How it got here (all versions and changes) is in `Data_Model.html`, published as an artifact: https://claude.ai/artifact/EHPCd6tJNDvKj14RwmwSH6. English names, each mapped to a concept term (see `GLOSSARY.md`). How the software works (orchestrator, workers, monitoring) is in [`Architecture.md`](Architecture.md).

Scope (Andreas, 2026-11-17): processing up to key info extraction. Added later, once the steps up to them work: user actions on sections, key infos, requirements, evidence and claims; the steps after key info extraction. Out of scope: tenants. No open model questions remain for this scope.

## Terms

Terms and their concept words are in [`GLOSSARY.md`](../GLOSSARY.md) at the repository root.

## User actions on the job pool

Status: in progress

An orchestrator reacts to events (job finished, user action), checks each job type's preconditions and puts only runnable jobs into the pool; workers run them. Each action invalidates everything below the changed object within its scope. Sections, key infos, requirements, evidence and claims are left out of this round (Andreas, 2026-11-17). Decided (Andreas, 2026-11-17): user actions on these are added later, once the processing steps up to them work.

| Action | Invalidates | Orchestrator queues |
|---|---|---|
| Start run | – | Everything whose precondition is met; at the press, every ready file without a batch gets the next batch number and its pages before it (v42, v43); a file ready after the press waits for the next one |
| Cancel | Nothing; the pool is cleared and the orchestrator adds nothing new; at most some token usage remains. No cancel of single jobs (Andreas, 2026-11-17) | – |
| Rerun | Everything processing made (with warning); the users' corrections (CORRECTION) stay (ADR-paragraph-82b-0009) | Everything, from OCR; new suggestions are written beside the corrections |
| Reset to before a job type (development tool; only with `stage_reset` in local and dev, never in prod) | That job type and every later one: their results and jobs are deleted (Andreas, 2026-11-23); the users' corrections, applied or waiting, stay (v48) | Nothing; Start run queues them again |
| Upload files | Nothing; the new files of one drop or choice form one UPLOAD (v53) | OCR of the new pages; grouping of the new pages per batch on the next start (v42) |
| Upload files into a document | The page, then its document as far as the page influences it | The steps the new pages need (OCR, embedding …), then the document; the user chooses the place in the document; no batch, no grouping (Andreas, 2026-11-25, v42) |
| Remove file, not started | The file, with its stored original, at once; nothing was built from it (v54) | Nothing |
| Remove file, started | Nothing yet: the file is marked ("wird entfernt") and waits for "Apply changes"; then the file with its pages, jobs and stored files, and the documents around them. A file that could not be read has no pages and goes at once after a confirmation (v55) | On "Apply changes", before the other changes: decide_border for the pages whose window held a removed one, then assemble_document |
| Remove page | Its document from sections down | Same |
| Reorder pages in a document | That document from sections down | Same |
| Move page to another document | Both documents from the classification down (type, date, reference numbers) (Andreas) | Same for both |
| Re-read page | The page, then its document | OCR, then the document |
| Turn a page by hand (automatic rotation wrong) | The page (turned version saved), then its document | OCR, then the document (Andreas, 2026-11-17) |
| Take a page out of its document / assign a free page | The one document affected, as for "move" | Same (Andreas, 2026-11-17) |
| Replace a page with a better photo | Via the duplicate flow: new page uploaded, old page marked duplicate; key infos on the old page are handled like a key info across a moved page (note, then rebuild) | Same (Andreas, 2026-11-17) |
| Change page classification | The page’s embedding; later, its document. Kept as a CORRECTION row (v48) | Same |
| Mark page duplicate / original | Its document | Same |
| Split document ("Hier trennen" on a page) | Sets the user's border before the page, kept as a CORRECTION of kind border and waiting for "Apply changes"; then the document becomes two, each from the type down (v52) | On "Apply changes": assemble_document for both, then the steps after it |
| Join documents ("Mit vorigem zusammenführen" on a document) | Sets the user's border before its first page, as for "split"; refused at a batch start and at a change between process and keep pages, allowed across a PDF's start or end and a folder change; then they become one, from the type down (v52). Choosing "Vorschlag" deletes the correction | On "Apply changes": assemble_document for the joined stretch, then the steps after it |
| Create document from free pages | – | Type, sections … |
| Remove document | Its pages are removed from further processing too (Andreas) | – |
| Change document type | Sections down | Sections … |
| Change document date | Nothing structural; status calculation | – |
| Edit / add / remove reference number | Matching of claims pointing to it | Matching |
| Mark document duplicate / original | Its key infos stop counting | Matching of affected claims |
| Bring back a page or document marked duplicate | Duplicates are never processed further, so it is treated like a new upload | Processing as for an upload (Andreas, 2026-11-17) |
| Link a reference number without document to a later document | Suggested by a note; the user confirms | Matching of claims pointing to it (Andreas, 2026-11-17) |

### Open

Rebuilt document (Andreas, 2026-11-17): pages do not change and key infos are attached to pages, so key infos (with their requirements, evidence, claims and user data) survive a rebuild. Only a key info that spans several pages including a moved or removed page is affected. Decided (Andreas, 2026-11-17):

- Line numbers start again on every page.
- After the sections are rebuilt, each surviving key info is re-attached to the new section covering its page and line.
- A key info that spans a moved or removed page held text from what are really separate documents, so it was wrong anyway; losing it and what hangs on it is acceptable. It triggers a note. When the user dismisses the note, the whole document and its key infos are rebuilt.
- If a move changes the document type, this also triggers a note; dismissing it rebuilds the document and its key infos (Andreas, 2026-11-17).
- Decided (Andreas, 2026-11-17): no soft delete; deleting is final after a confirmation, since soft delete loses the cascade (v32).
- Decided (Andreas, 2026-11-17): user changes are collected and processed on "Apply changes", like "Start run". May change later.
- Not now: correcting OCR text by hand; correcting page features by hand (the user splits the document instead) (Andreas, 2026-11-17).
- Not now: changing onboarding answers (Andreas, 2026-11-17).

Failing jobs: decided, see v23.

## Job types

Status: up to key info extraction

One job type per unit of work and object. Modelled up to key info extraction; the steps after it (evaluation into requirements and evidence, matching, evidence search V11) are decided later, and may be split into smaller steps, since errors from earlier stages made the prototype's checks there unreliable (Andreas, 2026-11-17).

| Job type | Per | Reads | Writes | Precondition | Follow-up candidates |
|---|---|---|---|---|---|
| ingest_file | File | File | Pages (image, index in file, sequence) | File uploaded | ocr_page per page; check_file_duplicate |
| check_file_duplicate | File | content_hash | Note if suspected | ingest_file done | – |
| ocr_page | Page | Page image | Text, PAGE_FEATURES, classification; turned image if needed (turn, save, read again inside the job) | Page exists | embed_page (if process); decide_border for each border whose window holds the page; check_page_duplicate |
| embed_page | Page | Text | PAGE.embedding | ocr_page done | – |
| check_page_duplicate | Page | Text and embedding of pages | Note if suspected | embed_page done | – |
| decide_border | Pair of neighbouring pages within a batch | PAGE_FEATURES of the window (discard pages skipped), separator between, folder change, same PDF file | border_before, border_score, border_rules | ocr_page done for every page in the window | assemble_document once a stretch has decided borders at both ends |
| assemble_document | Stretch of pages | Pages, borders | Document; document_id, position on its pages; attached_to_document_id for keep documents | Both borders decided (a batch's last page counts as a border once all its pages are read) | find_sections; check_document_duplicate |
| check_document_duplicate | Document | Texts of documents | Note if suspected | assemble_document done | – |
| find_sections | Document | Document text, title-page features | Sections; DOCUMENT_FEATURES (authority or not, which sections were found) | assemble_document done | classify_document |
| classify_document | Document | DOCUMENT_FEATURES, title_* of the first page, pages | document_type, short_title, stated_date, reference numbers (new, or linked to one without document) | find_sections done | extract_keyinfos per relevant section; check_reference_numbers |
| check_reference_numbers | Project | Reference numbers, dates | Notes (possible duplicates, date conflicts) | A reference number added or changed | – |
| extract_keyinfos | Section | Section text | Key infos (verbatim, page and line) | classify_document done | embed_keyinfo per key info; later steps to be decided |
| embed_keyinfo | Key info | Text | KEYINFO.embedding | extract_keyinfos done | – |

Decided (Andreas, 2026-11-23), ocr_page: it records what is on the page; grouping (decide_border) and document classification interpret it and make no calls of their own on the page image. It fills text on every page, all PAGE_FEATURES including the per-page judgments that later steps take as input (indicates_*, is_text_document, is_construction_plan, is_irrelevant), document_type_hint and the page's classification; it also reads all title_* features on every page (Andreas, 2026-11-25, v42). A page is turned at most twice. PAGE_FEATURES has no project_id: it is one row per page and cannot exist without its page, so the project is reached through the page (Andreas, 2026-11-23); finished_at is dropped (not needed). PDFs are split into pages and read page by page like photos (decided; it also gives the information page by page). Deviation from the concept (V03 "bei Plänen, Anlagenfotos und irrelevanten Seiten kein Text"), to settle with Thomas: text is read on every page.

Decided (Andreas, 2026-11-17): page turning stays inside ocr_page; duplicate checks are separate job types per level (file, page, document). Decided (Andreas, 2026-11-17): find_sections runs before the type is known: every document first gets a root section over the whole document, then all candidate section types are looked for beneath it; what was found is reported in DOCUMENT_FEATURES, which classify_document and later steps use.

Decided (Andreas, 2026-11-25, v42), grouping: grouping runs per batch, the files of one press of "Verarbeitung starten"; within a batch the api orders the files by relative path. The batch's first page and every change between process and keep pages (discard pages skipped) and between photos and PDF pages (v32) are fixed borders. discard pages belong to no document; a skipped discard page ("separator between") and a change of folder are weak inputs only. keep pages form documents of their own; assemble_document attaches each to the process document right before it (DOCUMENT.attached_to_document_id); a later batch never joins an older document. The border decision and the type decision sit behind a seam each, so a trained model can replace the rules later. Plan and reasons: `Grouping_and_Classification.md`.

Built in the document tracer (v47): DOCUMENT has its project and batch; its pages hold document_id and their position within it. A batch start is a fixed border; the prototype rules decide other borders from the read window and store the decision, confidence and fired rules. A confidence below the configured cutoff (0.7 initially) marks that border as unsure (since the plaque, `Unsure_Border_Plaque.md`: the border, not the documents beside it). Corrections of borders follow in later tickets.

Built with fixed borders and attachments (v50): a PDF's first page and the page after its last page are fixed borders, like the batch start and a change between process and keep pages (discard pages skipped); fixed borders are set before the rules and stored with their reason. Inside a PDF the rules decide, with "same PDF file" as a weak input beside "separator between" and "folder change"; the weak inputs have configured weights that together stay at or below the threshold, so they never make a border on their own. A discard page belongs to no document; its border_before is none. A border whose window still waits for an unread page is decided once that page is read. assemble_document leaves discard pages out and sets DOCUMENT.attached_to_document_id on each keep document to the nearest process document before it, whichever of the two is assembled first. **Deviation from the concept, to be confirmed by Thomas:** concept V04 and A03 keep a collected PDF as one document automatically ("Sammel-PDFs bleiben automatisch ein Dokument"); here a PDF may hold several documents (Andreas, 2026-12-07).

The tier cut (T-54, no schema change): a border is decided only on a window of read pages; one whose window reaches a page never read because of the tier stays undecided, marked in border_rules as waiting for the tier, and is decided again at the next press (Andreas, 2026-12-07). The cut is the last border decided before the limit; documents are assembled only up to it, so a document crossing it is not built. Each batch's pages without a document carry a reason derived on reading (irrelevant, not read yet, failed, not grouped yet); pages past the cut are only flagged as over the tier, never listed or counted, so the margin stays silent.

Built in the corrections tracer (v48, ADR-paragraph-82b-0009): a user's correction is a row of its own, CORRECTION, one per project, kind and object (now: a page's classification and, since v52, the border before a page). It keeps the suggestion it replaced, the model that made it (copied from PAGE.classification_model, v51; unknown for corrections carried over from PAGE.user_classification), the user's choice, who and when. A later correction of the same object replaces the row; undoing it deletes the row. Resets and reruns keep it; processing writes its new suggestion beside it on the object. It goes only with its object (database cascade from PAGE; later kinds get a column of their own for their object). PAGE keeps the applied classification and the waiting mark.

Built with split and join (v52, ADR-paragraph-82b-0009): the user's border before a page is a CORRECTION of kind border on that page, with the app's border it replaced as the suggestion (no model: the border rules carry none), the user's choice (new_document or continuation), who and when; choosing "Vorschlag" deletes it. PAGE keeps the user's border last applied (applied_border) and its waiting mark (border_pending) beside those of the classification; the waiting count of "Apply changes" counts each page with either mark once. Grouping follows the effective border: the applied user border, else the app's border_before; an undecided border, a discard page and a fixed border at a batch start or a process/keep change stay as they are (T-56: a user join on a page that became discard, and a join at a spot that became such a fixed border, lapse: the correction stays without effect and applies again once the spot allows it; a user split on a page that became discard moves to the next non-discard page of its batch unless that page has a user border of its own or starts a document anyway, the correction staying on its page; "Apply changes" names each lapsed or moved border with its kind, reason and target). "Apply changes" takes apart only the documents on both sides of a changed effective border and queues assemble_document for the stretches around it. decide_border writes only border_before, border_score and border_rules, so deciding a border again keeps the user's; a user border counts as sure (no unsure mark). Each change records document_split or documents_joined (page, user); confirming an unsure border records its own events (see below). A reset keeps the correction, applied_border and border_pending (completed in T-57). A decide_border result carries the classifications its window saw; if they changed before the result is applied, it is not saved but decided again, and assemble_document skips a stretch the current borders no longer make (T-56 acceptance fix).

Confirming an unsure border (T-93 acceptance, `Unsure_Border_Plaque.md`): "Passt" stores a CORRECTION of kind border with the app's own value (new_document), only where the border is unsure; it waits for "Änderungen anwenden" like every border decision (`border_pending` while the user's border differs from the one last applied; applying it rebuilds nothing; taking it back returns to the border last applied) (Andreas, 2026-12-15: "yes let it wait"). It records `border_confirmed` at the click; removing it records `border_confirmation_removed`; neither records `document_split` or `documents_joined`. Confirmations stored before 2026-12-15 count as applied. A confirmation is not counted as a change of the person, and otherwise behaves as the user's split: it survives resets and reruns and moves past a page that becomes irrelevant (Andreas, 2026-12-14: 12 a); a rerun cannot make a decided border one to decide again. Output: `border_unsure` means the app's split here is unsure and stays true after the user decides (it is the evidence that tells a resolved unsure border from the user's decision alone); `border_applied` gives the border last applied, on documents and pages.

Every suggestion of a page's classification carries the model that made it (`PAGE.classification_model`, v51), as the answer reports it (also a replayed or fake answer); a reset of reading clears it with the suggestion, and a correction copies it, so it shows which model the user disagreed with. Pages read before v51 have it empty (unknown).

A project agrees, or not, that its users' corrections may be used to tune the processing (`PROJECT.agrees_to_tuning`, off by default; v49). It counts only where the environment allows tuning with corrections (`tuning_with_corrections` in `config/<env>.yaml`, never in prod); set by hand with an admin command until a screen exists (ADR-paragraph-82b-0009).

Built with uploads (v53, T-108, `Remove_Files.md`): UPLOAD is what a user dropped or chose in one go, one request of the browser, with a number unique in the project, who and when. Every FILE belongs to one; a file continued after a break stays in its upload, and the new files of the same request form another. A request of which no new file is accepted makes none, and an upload goes with its last file. The next number is the highest one in use plus one. An upload is not a batch: its files may be started in several batches, and a batch may hold several uploads. The folder in its name (the one common top folder of its files) is derived from their paths, not stored.

Built with removing what is not started (v54, T-110, `Remove_Files.md`): a FILE without a batch is deleted at once, for good, after a confirmation; it has no pages, jobs or documents yet, so nothing is built again. Its UPLOAD goes with its last file, and pages counted and storage used fall because both are sums over the files there are. A removal takes all of its files or none: it is refused when one was started, is being uploaded, is gone or has other pages than confirmed. It records an EVENT `files_removed` (user) with the file names as shown (path within the folder), the number of files and pages, and in `emptied_uploads` the id and number of each upload that went because no file of it was left. Such an upload may have lost other files before, so this does not say that the removal took every file it ever had; the number may be used again by a later upload, the id never. The event starts nothing, so it is stored as processed (`processed_at` set at once). OBJECT_DELETION keeps each file in object storage that nothing points to any more and that is still to be deleted there: written in the transaction that deletes the row pointing to it, tried again from `due_at` on until the store has deleted the file, then due once more when every signed upload URL for it has run out (`created_at` plus `storage.signed_url_seconds`), and deleted after that. Unreadable files leave theirs the same way. A broken-off FILE (pending, without a sign of life) stays until the user removes or continues it; a new upload does not delete it (T-104).

Built with removing files of a batch (v55, T-111, `Remove_Files.md`): "Entfernen" on a FILE of a batch only marks it (`marked_for_removal`); "Doch behalten", or choosing the same file again, takes the mark back, and a stage reset leaves it. A marked file is one waiting change; other waiting changes of its pages do not count and are not applied while it is marked. "Änderungen anwenden" is one EVENT `apply_changes` whose details say which files the user confirmed (`remove`, their ids), whether the other waiting changes are applied (`changes`) and who asked (`removed_by`); without details it means changes only. The engine deletes these files first, in the transaction that handles the event: the FILE with its PAGE rows, their corrections, JOBs and the DOCUMENTs holding them; later files of the batch, and the batches after it, move up (`pages_before`), so the Akt has no gap. Their order stays. Pages whose border window held a removed page are decided again, and only the documents around them are built again. The first page left starts the batch; a batch without a file is gone, since a batch is only the number its files carry. Pages that were read stay counted against the tier: PROJECT.pages_read_removed keeps their number, and the pages that move up are read at the next start only (Andreas, 2026-12-17: also those of a file still being split: FILE.pages_to_read then keeps the number it had within the limit, until the next start empties it). The removal is recorded as `files_removed` (as in v54), marking and keeping as `files_marked_for_removal` and `files_kept`; none of these three starts anything. A worker may still be writing files of a deleted page: OBJECT_DELETION then names the jobs in `waits_for` and is held until they have ended or lost their lease; a key ending in "/" stands for everything below it.

## Entity-relationship diagram (v55)

```mermaid
erDiagram
USER ||--o{ PROJECT : owns
TIER ||--o{ PROJECT : limits
USER ||--o{ PROJECT_ACCESS : receives
PROJECT ||--o{ PROJECT_ACCESS : grants
PROJECT ||--o{ UPLOAD : receives
USER o|--o{ UPLOAD : makes
UPLOAD ||--|{ FILE : brings
PROJECT ||--o{ FILE : receives
USER o|--o{ FILE : uploads
PROJECT ||--o{ OBJECT_DELETION : leaves
FILE ||--|{ PAGE : yields
PROJECT ||--o{ DOCUMENT : contains
DOCUMENT o|--o{ PAGE : groups
DOCUMENT ||--o| DOCUMENT_FEATURES : described_by
DOCUMENT o|--o{ DOCUMENT : attaches
DOCUMENT o|--o{ DOCUMENT : duplicate_of
PAGE ||--o| PAGE_FEATURES : described_by
PROJECT ||--o{ CORRECTION : keeps
PAGE o|--o{ CORRECTION : corrected_by
USER o|--o{ CORRECTION : makes
PROJECT ||--o{ REFERENCE_NUMBER : knows
DOCUMENT o|--o{ REFERENCE_NUMBER : carries
DOCUMENT ||--o{ DOCUMENT_SECTION : has
DOCUMENT_SECTION o|--o{ DOCUMENT_SECTION : parent_of
PAGE ||--o{ DOCUMENT_SECTION : start_boundary
PAGE ||--o{ DOCUMENT_SECTION : end_boundary
PROJECT ||--o{ KEYINFO : contains
DOCUMENT_SECTION o|--o{ KEYINFO : originates
PAGE o|--o{ KEYINFO : starts
PAGE o|--o{ KEYINFO : ends
USER o|--o{ KEYINFO : authors
KEYINFO ||--o{ REQUIREMENT : stated_as
REQUIREMENT o|--o{ REQUIREMENT : parent_of
KEYINFO ||--o{ EVIDENCE : used_as
EVIDENCE ||--|{ EVIDENCE_CLAIM : claims
REFERENCE_NUMBER o|--o{ EVIDENCE_CLAIM : targets
REQUIREMENT o|--o{ EVIDENCE_CLAIM : matched_by
PROJECT ||--o{ NOTE : has
USER o|--o{ NOTE : resolves
NOTE ||--|{ NOTE_TARGET : concerns
DOCUMENT o|--o{ NOTE_TARGET : target
FILE o|--o{ NOTE_TARGET : target
PAGE o|--o{ NOTE_TARGET : target
REFERENCE_NUMBER o|--o{ NOTE_TARGET : target
KEYINFO o|--o{ NOTE_TARGET : target
REQUIREMENT o|--o{ NOTE_TARGET : target
EVIDENCE_CLAIM o|--o{ NOTE_TARGET : target
PROJECT ||--o{ EVENT : records
USER o|--o{ EVENT : triggers
PROJECT ||--o{ JOB : has
JOB ||--|{ JOB_TARGET : uses
JOB ||--o{ JOB_DEPENDENCY : waits_for
JOB ||--o{ JOB_DEPENDENCY : needed_by
FILE o|--o{ JOB_TARGET : target
PAGE o|--o{ JOB_TARGET : target
DOCUMENT o|--o{ JOB_TARGET : target
DOCUMENT_SECTION o|--o{ JOB_TARGET : target
KEYINFO o|--o{ JOB_TARGET : target
REQUIREMENT o|--o{ JOB_TARGET : target
EVIDENCE_CLAIM o|--o{ JOB_TARGET : target
PROJECT ||--o{ TOKEN_USAGE : costs
PROJECT ||--o| ENGINE_CLAIM : claimed_by
JOB o|--o{ TOKEN_USAGE : records
USER {
uuid id PK
string name
string email
string role
string pwd_hash
}
TIER {
uuid id PK
string name "unique, e.g. basis"
string label "shown, e.g. Basis"
int planned_pages
int page_margin_percent "pages read: planned plus margin"
bigint max_project_bytes "storage for uploads"
bool is_default "new projects get it; exactly one"
}
PROJECT {
uuid id PK
uuid owner_user_id FK
uuid tier_id FK
string name
string address
bool agrees_to_tuning "corrections may be used for tuning; default false"
datetime created_at
int pages_read_removed "pages that were read and then removed with their file; they stay counted against the tier"
datetime updated_at
datetime deleted_at
}
PROJECT_ACCESS {
uuid id PK
uuid project_id FK
uuid user_id FK
string access_tier
}
UPLOAD {
uuid id PK
uuid project_id FK
int number "unique per project; the highest in use plus one"
uuid uploaded_by_user_id FK "nullable"
datetime uploaded_at
}
FILE {
uuid id PK
uuid project_id FK
uuid upload_id FK "the upload it first came with"
uuid uploaded_by_user_id FK "nullable"
string file_type "image or pdf"
string original_name "confidential"
string path
string relative_path "nullable, path within an uploaded folder; confidential"
bigint size_bytes "declared on upload, checked against the stored file"
string upload_state "pending or ready"
string content_hash "nullable until ready"
int page_count "nullable until ready"
int upload_position "order within the batch, set by the api by relative path"
int batch "nullable, set on Verarbeitung starten; empty when uploaded into a document"
int pages_before "nullable, pages of all earlier files in Akt order, counted on upload; set with the batch"
string duplicate_state "nullable, original or duplicate"
datetime uploaded_at
datetime upload_seen_at "last sign of life of a pending upload"
bool marked_for_removal "the user removed it from its batch; deleted with Änderungen anwenden"
int pages_to_read "nullable, pages read once it is split, after a removal moved more of them up into the limit; empty: all within it"
}
OBJECT_DELETION {
uuid id PK
uuid project_id FK
string key "file in object storage, relative to the project; ending in / : everything below it"
uuid_array waits_for "jobs that may still write there; not tried before it is empty"
datetime due_at "not tried before; moved on by each try"
datetime created_at
}
PAGE {
uuid id PK
uuid project_id FK "every content row carries its project"
uuid file_id FK
uuid document_id FK "nullable"
int file_page_index "0 for an image"
int position "place within its document; set by grouping, changed by moves"
int sequence "place in the original Akt; set from the batch order, never changed by moves"
string image_path "rendered or rotated version"
string classification "process, keep, discard; set by ocr_page"
string classification_model "nullable, model that suggested the classification; set by ocr_page, cleared with it"
string applied_classification "nullable, the user's choice last applied; kept by resets"
boolean classification_pending "a change awaits application"
string border_before "open, new_document, continuation, none (discard page)"
float border_score "nullable, confidence 0 to 1 that border_before is right"
jsonb border_rules "nullable, fixed border or names of the rules that fired"
string applied_border "nullable, the user's border last applied: new_document or continuation; kept by resets"
boolean border_pending "a change of the user's border awaits application"
string duplicate_state "nullable, original or duplicate"
text text "OCR text of this page; confidential"
vector embedding "nullable, from text"
string embedding_model "nullable, model of the vector"
}
CORRECTION {
uuid id PK
uuid project_id FK "every content row carries its project"
string kind "page_classification or border; page order follows"
uuid page_id FK "nullable, the corrected page; one column per kind of object"
string suggestion "nullable, the suggestion the correction replaced"
string suggestion_model "nullable, model of that suggestion; empty: unknown"
string choice "the user's choice"
uuid user_id FK "nullable, who; empty: unknown (carried over)"
datetime corrected_at
}
PAGE_FEATURES {
uuid id PK
uuid page_id FK "one per page"
int page_number "nullable, as printed"
int total_page_number "nullable, of x"
string reference_number_raw "nullable, as read on the page"
date date "nullable, as read on the page"
string document_type_hint "nullable, the likely kind of the page (concept kinds, D04, V03)"
bool is_text_document
bool is_construction_plan
bool is_irrelevant
bool has_letterhead
bool has_subject
bool has_stamp
bool indicates_new_document
bool indicates_finished_document
bool indicates_continuation
bool title_authority "nullable until read; all title_ features read on every page"
bool title_reference_number "nullable"
bool title_gegenstand_der_amtshandlung "nullable"
bool title_ort_der_amtshandlung "nullable"
bool title_beginn_der_amtshandlung "nullable"
bool title_verhandlungsleiter "nullable"
bool title_anwesende_personen "nullable"
bool title_verhandlungsschrift "nullable"
bool title_bescheid "nullable"
bool title_spruch "nullable"
bool title_betreff "nullable"
}
DOCUMENT_FEATURES {
uuid id PK
uuid document_id FK "one per document"
bool is_authority_document
string subtype_hint "nullable, e.g. email, data sheet"
bool has_gegenstand
bool has_organe
bool has_verhandlungsleiter
bool has_verfahrensanordnung
bool has_stellungnahme
bool has_auflagen
bool has_bescheid_spruch
bool has_rechtsgrundlage
bool has_rechtsmittelbelehrung
bool has_verfahrenskosten
bool has_ergeht_an
}
DOCUMENT {
uuid id PK
uuid project_id FK
int batch "the upload batch whose pages form the document"
uuid attached_to_document_id FK "nullable, main document of an attachment"
uuid duplicate_of_document_id FK "nullable, original of a duplicate"
string document_type
string short_title "nullable, generated; confidential"
date stated_date "nullable, date written in the document"
string duplicate_state "nullable, original or duplicate"
}
REFERENCE_NUMBER {
uuid id PK
uuid project_id FK
uuid document_id FK "nullable, null = document missing"
string raw "as read"
string normalized "unique per project"
date stated_date "nullable, known date; also from a Pruefdokument when the document is missing"
}
DOCUMENT_SECTION {
uuid id PK
uuid document_id FK
uuid parent_section_id FK
uuid start_page_id FK
uuid end_page_id FK
int start_line
int end_line
string section_type
}
KEYINFO {
uuid id PK
uuid project_id FK
uuid source_section_id FK "nullable"
uuid start_page_id FK "nullable"
uuid end_page_id FK "nullable"
uuid author_user_id FK "nullable, set for comments"
int start_line "nullable"
int end_line "nullable"
string creation_method "extraction, agent, user, onboarding"
text text "verbatim document text, stored copy; confidential"
vector embedding "nullable, from text"
string embedding_model "nullable, model of the vector"
}
REQUIREMENT {
uuid id PK
uuid keyinfo_id FK
uuid parent_requirement_id FK "nullable"
string point_raw "nullable, as written, e.g. 4.2, IV, b)"
int point "nullable, last level as integer"
string category "nullable, 13 subject categories"
interval time_interval "nullable"
text summary "generated; confidential"
}
EVIDENCE {
uuid id PK
uuid keyinfo_id FK
string kind "erfuellt, teilweise, mangelhaft, nicht_erfuellt, hinfaellig, ersetzt"
text summary "generated; confidential"
}
EVIDENCE_CLAIM {
uuid id PK
uuid evidence_id FK
uuid target_reference_number_id FK "nullable"
uuid requirement_id FK "nullable, null = not matched"
string target_point_raw "nullable, as written"
int target_point "nullable, last level as integer"
string matched_by "code, llm, user"
}
NOTE {
uuid id PK
uuid project_id FK
uuid resolved_by_user_id FK "nullable"
string severity
string status "open, resolved"
text text "confidential"
text resolution "nullable, what was decided; confidential"
datetime created_at
datetime resolved_at "nullable"
}
NOTE_TARGET {
uuid id PK
uuid note_id FK
uuid document_id FK "nullable"
uuid file_id FK "nullable"
uuid page_id FK "nullable"
uuid reference_number_id FK "nullable"
uuid keyinfo_id FK "nullable"
uuid requirement_id FK "nullable"
uuid evidence_claim_id FK "nullable"
}
EVENT {
uuid id PK
uuid project_id FK
uuid user_id FK "nullable, set for user events"
string origin "user or autonomous"
string event_type "user actions and events that mean something to the user, e.g. start_run, page_moved, apply_changes, document_built; no job_done"
jsonb details "ids and labels of the objects concerned, roles (from, to), old and new values; confidential"
datetime created_at
datetime processed_at "nullable; set at once for an event that starts nothing"
}
JOB_DEPENDENCY {
uuid id PK
uuid job_id FK "the waiting job"
uuid depends_on_job_id FK "must be done first"
}
JOB_TARGET {
uuid id PK
uuid job_id FK
string access "read or write"
uuid file_id FK "nullable"
uuid page_id FK "nullable"
uuid document_id FK "nullable"
uuid section_id FK "nullable"
uuid keyinfo_id FK "nullable"
uuid requirement_id FK "nullable"
uuid evidence_claim_id FK "nullable"
}
JOB {
uuid id PK
uuid project_id FK
string job_type "task to run; preconditions per type in code"
string status "waiting, queued, done, failed; running is known in Redis only"
int priority "0 fast lane (Apply changes), 1 normal (also Start run)"
int attempts "all attempts, at most max_attempts"
int failures "task failures; the first is retried, the second is lasting"
int timeout_seconds "raised on retry"
string worker_id "nullable, from the result"
text error "nullable"
datetime created_at
datetime started_at "nullable, from the result"
}
TOKEN_USAGE {
uuid id PK
uuid project_id FK
uuid job_id FK "nullable, cleared when the job is deleted"
string job_type "kept when the job is gone"
datetime created_at
int input
int reasoning
int output
string model
string result_key "unique, nullable: result id (else job and attempt), n-th count; a result read twice counts once"
string waste "nullable: empty when the tokens paid for a used result; else failed, not_applied, ignored, lease_lost, too_late, put_back"
}
ENGINE_CLAIM {
uuid project_id PK "FK"
bigint epoch "raised by each claim of the project; every engine transaction checks it"
}
```

## Confidential columns and embeddings

- **Confidential** (marked in the diagram; go through the field cipher of the architecture, section 9; today it
  passes values through): FILE.original_name, PAGE.text, DOCUMENT.short_title, KEYINFO.text, REQUIREMENT.summary,
  EVIDENCE.summary, NOTE.text, NOTE.resolution, EVENT.details.
- **Not marked**, because SQL needs them in plain form: reference numbers (unique per project, matching), page and
  document features, embeddings, ids, dates, status values. Once encrypted, text search on the marked columns runs in
  the application after decrypting.
- **embedding_model** on PAGE and KEYINFO names the model that produced the vector; changing the embedding model
  means re-embedding a project, and this column shows which vectors are stale.

## Open questions

Status: tidied 2026-11-17

### Open, in scope

- Nothing open for the current scope (2026-11-17).
- Keeping history: no soft delete, deleting is final after a confirmation; soft delete loses the cascade (v32).
- DOCUMENT short title: generated, v32.
- Mixed sources: a document may hold pages from several files, e.g. several photos; a photo series does not continue a PDF document (v32); a change between photos and PDF pages is a fixed border (v42).

### Deferred until the steps before them work (Andreas, 2026-11-17)

- Processing steps after key info extraction (evaluation, matching, V11 search), possibly split further.
- Conflicting evidence on one requirement: newer counts more (stated date); the exact rule belongs to matching.
- User actions on sections, key infos, requirements, evidence and claims, including human overrides of a requirement's status (D02) and the reasoning shown with it.
- Correcting OCR text or page features by hand.
- Recognising duplicate reference numbers (OCR misreads): implementation detail; the outcome is already modelled as a note suggesting a merge.

### Out of scope

- Tenants, plans, roles per tenant, project master data (concept D43, D05, D06, D10).
- When tenants come in: TENANT and the project's link to tenants; the project is the unit of separation, content
  rows hang on project_id, Row Level Security checks project access (architecture, ADR-paragraph-82b-0008).

### Needs Thomas's agreement (deviations from the concept)

- Key info split into KEYINFO, REQUIREMENT, EVIDENCE, EVIDENCE_CLAIM; the concept (D46) has one shared Key-Info object.
- A missing document is a REFERENCE_NUMBER without document, not an empty Bescheid (D04).
- Duplicates are decided by the user through notes and marked with duplicate_state (D02, V04).
- No tenant (D43).
- Definition of "Akt" for `GLOSSARY.md` (e.g. all files, pages and documents of a project?); left open for Thomas (Andreas, 2026-11-18).

### Decided, kept for reference

- Rerun (Andreas, 2026-11-16; amended 2026-12-07, ADR-paragraph-82b-0009): a rerun deletes everything processing made. The users' corrections stay and processing writes its new suggestions beside them (D02: "human corrections are never overwritten"); Thomas confirms this against D02 before prod. Before it runs, the user confirms a warning. The rerun itself is kept as a user event.
- Values of EVIDENCE.kind (Andreas, 2026-11-16/17): more may follow.
  - erfüllt, hinfällig and ersetzt end the processing of the requirement; all others need further processing.
  - ersetzt: a Bescheid repeats a requirement of a Verhandlungsschrift; the old requirement is replaced by the Bescheid's. Preferably set on the parent requirement; the model also allows it on a child. A Verhandlungsschrift requirement the Bescheid does not repeat stays open.
  - mangelhaft: something was done, but not enough or wrong. Concept D04 "ergänzt" counts as mangelhaft.
  - nicht erfüllt: nothing found, or a document states it is not fulfilled.
  - teilweise erfüllt: a passage states it, or a child requirement is teilweise erfüllt.
- Status is calculated, not stored (Andreas, 2026-11-16): from the matched evidence (EVIDENCE.kind via the claims) and the child requirements. EVIDENCE.kind holds what a passage says. Newer information counts more; "newer" means the date stated in the document, not the upload date.
- Parent status (Andreas, 2026-11-17): a parent with its own terminating status (erfüllt, hinfällig, ersetzt) keeps it and does not look at its children. Otherwise its status is strictly the worst child status; its own non-terminating evidence no longer counts. Reason: there can always be newer information not found yet. Order from worst to best: nicht erfüllt < mangelhaft < teilweise erfüllt < ersetzt < hinfällig < erfüllt. Example: children {nicht erfüllt, erfüllt} give nicht erfüllt.
- Borders (Andreas, 2026-11-17): border_score is a confidence (0 to 1); border_rules keeps the rules that fired; no grey-zone value, a low confidence creates a note (v31); until NOTE is built (T-24) a low confidence is only marked in the documents view (v42).

### Solved in later versions

- Requirement has no Auflage number: point_raw and point, v7/v11.
- Document lacks Geschäftszahl and date; several per document: REFERENCE_NUMBER v9–v12, DOCUMENT.stated_date v6.
- No author or context on KEYINFO: author_user_id v4; comments via NOTE and NOTE_TARGET, v13.
- No event log: EVENT, v26.
- Order of pages: position within the document, v17; sequence as the place in the original Akt, v42.
- Embedding per page: column on PAGE, v15.
- Job target link or dependency table: both, JOB_TARGET v24 and JOB_DEPENDENCY v28.
- Requirement side (v3 list): number v7; status calculated (v5); superseded_by replaced by kind ersetzt, v22; origin always a key info, v21; derived_from not needed. Override marker and reasoning: deferred (see above).
- Requirement and KeyInfo as separate tables: kept and refined; needs Thomas (see above).
- No tenant: out of scope.

## Review per table

Status: done

Missing fields and open decisions, table by table. Gone through on 2026-11-17; what is left open is listed under "Open questions".

| Table | Missing or undecided | Source |
|---|---|---|
| PROJECT, USER, TENANT | Out of scope (Andreas, 2026-11-17): tenants, plans and roles per tenant hardly affect how a project is processed, so this model leaves them out. USER, PROJECT and PROJECT_ACCESS stay as placeholders. Tenant, plan, roles and project master data (Branche, onboarding answers) are modelled separately later. | Concept D43, D05, D06, D10 |
| TIER | Decided (Andreas, 2026-11-23): a table, edited in the database, because the values will change. A project's tier limits the storage for uploads and the pages read (planned pages plus margin); pages beyond are kept, read after a move to a larger tier. Starting values Basis 150, Pro 500, Enterprise 1000 pages, +10 %, storage page limit × 10 MB × 2. Replaces the undescribed `PROJECT.tier` text. Later a tenant's booked plan may set it. | Concept D16 (plan names, assumption), D19 (pricing by page count, open) |
| FILE (upload state) | Decided (Andreas, 2026-11-23): the browser uploads straight to object storage; a FILE row is pending from the signed URL on and ready once the stored file is checked; only ready files are processed. A pending upload without a sign of life (`upload_seen_at`) for a while counts as interrupted (Andreas, 2026-11-25). | Architecture section 7 |
| DOCUMENT | Short title: short_title, v32. Document-level duplicate: duplicate_state, v18. Empty Bescheid as document without pages: replaced by a REFERENCE_NUMBER without document, v12 | Prototype, D04 |
| PAGE | sequence: position per document in v17; sequence reintroduced as the place in the original Akt, v42. Embedding: on the page, decided in v15 | A02, V03 |
| DOCUMENT_SECTION | Decided (Andreas, 2026-11-17): section types depend on the document type. Bescheide and Verhandlungsschriften have a clear, predictable layout, so a fixed set of types is looked for (prototype: Gegenstand, Stellungnahme, Bescheid/Spruch, Auflagen, Verfahrenskosten, Rechtsmittelbelehrung, Rechtsgrundlage, …). Every document (authority or not) gets a root section over the whole document; further sections sit beneath it (Andreas, 2026-11-17). Consequence: every document has at least one section, so a key info from a document always has a source_section_id. The allowed types per document type live in the code configuration for now (Andreas, 2026-11-17). | D04, V06 |
| REQUIREMENT | Auflage number (added in v7); superseded_by: no column. Decided (Andreas, 2026-11-17): when a Bescheid repeats requirements of a Verhandlungsschrift, the Bescheid passage becomes a key info whose evidence has one claim per repeated requirement. All evidence already matched to the Verhandlungsschrift requirement moves to the Bescheid requirement, the more relevant document. This evidence gets the new kind ersetzt, which ends the old requirement like hinfällig (Andreas, 2026-11-17). Decided (Andreas, 2026-11-17): ersetzt is preferably set on the parent requirement, which fits the domain better; the model also allows it on single child requirements. A Verhandlungsschrift requirement the Bescheid does not repeat stays an open requirement and is evaluated like any other. origin when there is no key info (always a key info, v21); derived_from: not needed. Decided (Andreas, 2026-11-17): a sub-requirement keeps its own key info (verbatim, e.g. a Brandschutzplan point) and its parent; which evidence led to it is traced through the document (its key info and the evidence's key info sit in the same document). subject category: kept, v22 | V10, D04, D42 |
| EVIDENCE_CLAIM | Raw Geschäftszahl and date on the claim: not needed, decided in v7 | V10, D04 |
| EVENT_LOG (new) | Automatic decisions, corrections, accesses: EVENT with origin user or autonomous, v26; accesses go to the separate monitoring store | Concept D02, D03, D06 |
| REFERENCE_NUMBER | How possibly identical numbers (OCR misreads) are recognised: an implementation detail, decided by trying what works best. The model already covers the outcome: a suspected duplicate is flagged with a note that suggests a merge, and the user merges (Andreas, 2026-11-16, confirmed 2026-11-17) | v12 |
| NOTE | Decided (Andreas, 2026-11-16): every data conflict (possible duplicate numbers, document date vs number date, …) creates a note for the user, since the system cannot guess the right answer. Decided in v13: link table NOTE_TARGET (variant a). How a note points to what it is about. Today one nullable column per target type, only one used. A conflict usually concerns two or more objects (two numbers, a document and its number). Options: (a) a link table NOTE_TARGET with several targets per note; (b) target_type + target_id as in JOB, no foreign keys; (c) one nullable column per type with a check that exactly one is set. Open/resolved, who and how: added in v14. | v12 |
| JOB | Shape of the job pool: JOB_TARGET v24, JOB_DEPENDENCY v28 | Open question v2 |

Changes v7 → v8

2026-11-16

| Change | What | Why |
|---|---|---|
| new | ZAHL: a Geschäftszahl of the project, on its own, once per normalized form | A Zahl without any document shows that a document is missing (Andreas, 2026-11-16); no empty placeholder document needed |
| changed | DOCUMENT_ZAHL is now the link document ↔ Zahl, with the Zahl as read on that document | A document can carry several Zahlen, and one Zahl often appears on several documents (Verhandlungsschrift and Bescheid of the same proceeding) |
| changed | EVIDENCE_CLAIM.target_document_id → target_zahl_id | A claim can point to a Zahl whose document is not in the file |
| new | EVIDENCE_CLAIM.target_date (nullable) | Prüfdokumente name Zahl and date; the date tells apart several documents under one Zahl |

Differs from concept D04, which creates an empty Bescheid document; goes to Thomas. ZAHL also comes close to the "Verfahren" proposal in D45 (a proceeding identified by its Geschäftszahl).

Changes v6 → v7

2026-11-16

| Change | What | Why |
|---|---|---|
| new | REQUIREMENT.number: the Auflage number as written (text, e.g. "4", "4.2", "III") | Matching by Geschäftszahl + number compares it with EVIDENCE_CLAIM.target_point |
| decided | No Geschäftszahl stored on the claim. It is read from the key info's text and the documents (DOCUMENT_ZAHL) and resolved straight to target_document_id | Andreas, 2026-11-16; a reviewed Bescheid missing from the file is the empty Bescheid document of concept D04, so the target is always a document |
| derived | A requirement's Geschäftszahl comes from its key info's document | No second copy on the requirement |

Changes v5 → v6

2026-11-16

| Change | What | Why |
|---|---|---|
| new | DOCUMENT.stated_date: the date written in the document (nullable when unreadable) | Newer information counts more; the upload date says nothing about history |
| new | DOCUMENT_ZAHL: Geschäftszahlen of a document, as read and normalized | A document can carry several (D40); OCR often misreads them, so matching compares the normalized form |
| decided | Date and Geschäftszahl belong to the document | Andreas, 2026-11-16 |

Changes v4 → v5

2026-11-16

| Change | What | Why |
|---|---|---|
| decided | KEYINFO.text is the document's own text, stored as a copy | An OCR rerun must not silently change what a requirement says |
| dropped | KEYINFO.invalidated_at (proposed, then removed) | A project rerun deletes and rebuilds all key infos, so nothing is left to invalidate (Andreas, 2026-11-16) |
| new | REQUIREMENT.summary and EVIDENCE.summary: short generated wording | Tells apart several requirements or evidences of one key info ("Brandschutzplan und Fluchtwegekonzept fehlen") |
| moved | Conclusion from EVIDENCE_CLAIM.conclusion to EVIDENCE.kind (erfüllend, mangelhaft …) | The evidence carries its kind; a passage with mixed results ("1–5 erfüllt, 6 hinfällig") becomes two evidences on the same key info |
| removed | Source kind (Bestätigung, passage, comment) as a field on EVIDENCE | Follows from the key info's origin (creation_method, author, document) |
| decided | One key info can hold several requirements; EVIDENCE stays a table of its own | Andreas, 2026-11-16 |

Changes v3 → v4

2026-11-16

| Change | What | Why |
|---|---|---|
| changed | KEYINFO is now only the text section: place (section, pages, lines), text, origin, author | One passage can be a requirement and evidence at once (Prüfdokument "erfüllt, zusätzlich …"; Brandschutzplan point as evidence and sub-requirement) |
| changed | REQUIREMENT keeps only its role fields and points to a KEYINFO; text and place columns moved to KEYINFO | Place and text exist once |
| new | EVIDENCE: role "statement about a requirement", points to a KEYINFO | Counterpart to REQUIREMENT |
| renamed | KEYINFO_CLAIM → EVIDENCE_CLAIM, hangs on EVIDENCE | Claims belong to the evidence role, not to the text |
| new | KEYINFO.author_user_id; a comment is a KEYINFO without place but with author | Concept D46: origin is a document or a user |
| decided | Text section shared, roles split into requirement and evidence | Andreas, 2026-11-16 |

Fits concept D46 closely: "one Key-Info object, different types" becomes "one Key-Info text section, different roles".

Changes v2 → v3

2026-11-16

| Change | What | Why |
|---|---|---|
| new | KEYINFO_CLAIM: one row per point a piece of evidence claims; each claim matches at most one requirement | Simple one-to-one matching without duplicating the evidence; unmatched points stay visible |
| moved | target_document_id, target_point, requirement_id, conclusion from KEYINFO to KEYINFO_CLAIM | These describe one claimed point, not the passage |
| new | KEYINFO_CLAIM.matched_by (code, llm, user) | Shows how a match came about; user matches must not be overwritten |
| removed | Relations DOCUMENT → KEYINFO (matching scope) and REQUIREMENT → KEYINFO | Now run through the claim |
| decided | Evidence is stored once; no copies per point | Andreas, 2026-11-16 |

Assumed, please confirm: the conclusion sits on the claim (so "1–5 erfüllt, 6 hinfällig" works within one passage); evidence without a number starts with one claim without target_point, and matching adds a claim for each further requirement it fits.

Changes v1 → v2

2026-11-16

| Change | What | Why |
|---|---|---|
| renamed | REFERENCE_FILE → FILE: one item a user uploaded, image or PDF | Clear split between upload and page |
| new | PAGE: an image file or one page of a PDF; documents group pages | PDFs can be split and regrouped during processing |
| changed | Start/end boundaries of DOCUMENT_SECTION, REQUIREMENT, KEYINFO point to PAGE | Source references stay exact to the page |
| new | FILE.content_hash, FILE.uploaded_by_user_id | Exact copies before OCR; who uploaded |
| new | PAGE.duplicate_of_page_id, rotation, classification, image_path | Page duplicates, rotated version, irrelevant or plan pages |
| changed | NOTE: document, file and page are optional targets | A note may concern only the project or a document |
| removed | PIPELINE_RUN, STAGE_PROGRESS | Event-based job pool instead of a pipeline |
| new | JOB (placeholder); TOKEN_USAGE hangs on the job | Usage stays tracked; job pool shape not yet decided |
