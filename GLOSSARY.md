# paragraph82b

Processing of a building's files (Akt) into documents, key information and obligations, and the job pool that does
it. Code and model use the English term; each maps to one term of the concept in `infos/` (German, with its ID).

## Project and people

**Project** (Betriebsobjekt / Projekt, D03):
The premises whose files are processed. All content belongs to exactly one project; it is the unit of separation.

**User** (Nutzer, D43):
A person who works in the application.

**Project access** (Zugriff, D43):
The right of a user to work on a project.

**Tier** (Paket; the concept's Plan, D16, is booked by a tenant):
What a project may use: storage for uploads and the pages read (planned pages plus a margin). Pages beyond are kept
but not read until the project moves to a larger tier.
_Avoid_: plan (the tenant's booking), quota (for the tier itself)

**Page limit** (Seitenkontingent):
The pages a project's tier lets it read: planned pages plus margin, counted in upload order. Users see only the
planned pages; the margin is a silent grace.

**Tier cut** (Tarifgrenze):
Where grouping stops in a batch that reaches beyond the page limit: the last border decided with its whole window
read. A border whose window needs a page beyond the limit waits for a larger tier. Pages after the cut form no
document and are shown only as "über dem Tarif", never listed or counted, so the margin stays silent.
_Avoid_: tier limit (that is the page limit)

## Akt

**File** (Datei):
One item a user uploaded: an image or a PDF.
_Avoid_: reference file, upload (for the single item)

**Upload** (Upload):
The files a user dropped or chose in one go, numbered per project; a file continued after a break stays in its
upload. Once started, its files belong to a **batch**, which may hold several uploads.
_Avoid_: batch (for the files of one upload)

**Broken-off file** (abgebrochen):
A file whose upload ended before it arrived whole. It stays until the user removes or continues it.
_Avoid_: failed file (a file that arrived but could not be read)

**Page** (Seite, D44):
An image file, or one page of a PDF.

**Page classification** (Einstufung, V03):
What happens to a page: `process` (Aktenseite, wird ausgewertet), `keep` (nicht ausgewertet, aber relevant: plans,
photos of the plant; stored and shown with the reason), `discard` (irrelevant: folder spines, failed shots; still
visible and restorable, A04). Set by ocr_page.
_Avoid_: akt, kept, irrelevant (earlier values)

**Document type hint**:
The likely kind of a single page as ocr_page reads it, using the concept's kinds (D04, V03); input for document
classification, which decides the document's type.

**Document** (Dokument, D44):
Pages that belong together as one document, e.g. one Bescheid.

**Document section** (Abschnitt, D04, V06):
A part of a document, such as the requirements part of a Bescheid; sections can contain sections.
_Avoid_: section alone where a page range could be meant

**Reference number** (Geschäftszahl, D04, D40):
The number an authority gives a matter; documents carry it.
_Avoid_: Zahl, GZ, Aktenkennzahl

## Knowledge

**Key info** (Key-Info, D46):
A verbatim text passage of a document that matters for the obligations.
_Avoid_: key information (as a code name), extract

**Requirement** (Auflage, D47, D42):
An obligation stated in a key info. A requirement under another one is a sub-requirement (Unterauflage).

**Requirement point** (Auflagenpunkt / Nummer, D04):
The number of a requirement in its document.

**Evidence** (Bestätigung / Nachweis, D47, V11):
A key info that shows how far a requirement is met. Its kinds keep the German values: erfüllt, teilweise erfüllt,
mangelhaft, nicht erfüllt, hinfällig.

**Evidence claim** (Zuordnung):
The link from an evidence to the requirement or reference number it is about.
_Avoid_: match, mapping

**Note** (Hinweis):
A message to the user about something that needs attention, e.g. a suspected duplicate.
_Avoid_: warning, alert

## Processing

**Run** (Verarbeitung):
The processing of a project's files, started by the user with "Start run"; it does the **new work**, the
**retry**, or both, as the user chooses, never the **waiting changes**.

**Batch** (Stapel):
The files that became ready before one press of "Start run" and had no batch yet, with their pages; a
**document** never reaches across the start of a batch. A batch stays when stages are reset.
_Avoid_: upload (one upload may end up in several batches, and one batch may hold several uploads)

**Paused batch** (angehaltener Stapel):
A **batch** of which no further job starts until the user resumes or removes it; jobs already running finish.
_Avoid_: stopped, cancelled

**New work** (neue Arbeit):
Files and pages never tried, including pages that come within the page limit later (e.g. after a move to a larger
tier) and pages read before a later step existed; additional data, not failures.
_Avoid_: pending work, backlog

**Retry** (erneuter Versuch):
The user action that queues a new job for each job whose latest attempt failed ("Fehlgeschlagene erneut
versuchen"); unlike an **attempt**, which the engine makes by itself.
_Avoid_: rerun, restart

**Event** (Ereignis):
Something that happened in a project: a user action, or a result that means something to the user.
_Avoid_: message, signal

**Suggestion** (Vorschlag):
What processing proposes for one object, e.g. a page's classification; what the quality of processing is measured
on.
_Avoid_: prediction, app result

**Correction** (D02):
A user's choice that replaces the **suggestion** for one object, e.g. a page's classification, a border, a page
order, a **document**, a link between documents, a **key info** or a **requirement**; it stays when the object is
processed again.
_Avoid_: label, override (the tracker term [**Override**](#tracker) is something else)

**Waiting change** (wartende Änderung):
A **correction**, or its undoing, or a **removal** that has not yet been handed to processing with **Apply
changes**. Its sign on a page is the **waiting mark**; nodes above count their waiting changes.
_Avoid_: pending change, unsaved change

**Removal** (Entfernen):
The final deletion of files with their pages. In a started **batch** the files are marked first and can be kept until
**Apply changes**; a whole batch, or files not started, go at once after a confirmation.
_Avoid_: discard (a **page classification**; the page stays)

**Apply changes** (Änderungen anwenden):
The user action that hands the collected **corrections** and **removals** of a project to processing as one event.

**Move** (Verschieben):
A **correction** that places a page after another page, in the same or another **document** of the project; it
also covers reordering pages within a document.
_Avoid_: reassignment, drag

**History** (Verlauf):
The list of a project's **corrections** and their undoings as the user made them, newest first; any step in it can
be undone, together with the later steps that changed the same object.
_Avoid_: log, audit trail, changelog

**Job** (Verarbeitungsschritt):
One unit of work on one object, e.g. reading one page.
_Avoid_: task, step

**Job type**:
The kind of a job, e.g. `ocr_page`; it fixes the job's inputs, result and follow-ups.

**Job target**:
An object a job reads or writes.

**Attempt**:
One try at running a job; a job runs again with the next attempt after a crash or a lost lease.

**Engine**:
The processing logic of one project. It consumes the project's events and job results and is the only writer of
the project's processing state.
_Avoid_: project orchestrator

**Orchestrator**:
A process that hosts the engines of many projects and knows no project logic.

**Worker**:
A process that runs jobs of any project. It does not access the database.

**Job pool**:
All jobs of all projects that may run now, shared by all workers.
_Avoid_: pipeline

**Lane**:
The part of the job pool for one model provider, or `code` for jobs without a model call.
_Avoid_: queue (for the lane as a whole)

**Fast lane**:
The priority of jobs that come from "Apply changes"; they go before waiting jobs of other projects.

**Project cap**:
The largest number of a project's jobs in the job pool at the same time.

**Result stream**:
The channel through which workers return the results of one project's jobs to its engine.

## Quality

**Golden dataset**:
One representative project with correct documents, document types and a sample of key infos, used to measure
processing quality; its folder structure and its **corrections** give its **reference dataset**.

**Reference dataset**:
The known correct state of a project's pages in one fixed format: from the **golden dataset**, or from a project's
**corrections**; what processing is measured against.
_Avoid_: labels, ground truth, snapshot

**Side tool**:
A tool that only serves checking or tuning the processing, e.g. comparing a run against a **reference dataset**; no
user of the application needs it, and it is not part of the application.
_Avoid_: golden machinery, test harness

## Tracker

**Status marker**:
The one marker after a ticket's title that shows its stage: `[status: new]`, `ready`, `merged`, `reviewed` or
`accepted`; it only moves forward, is never removed, and an entry carries at most one.

**Gate**:
The rule that a ticket may be `ready` or later only when its spec is grilled; the pre-commit check and the spawn
guard enforce it, and only an **Override** lifts it.

**Decider**:
A person who may accept a ticket or write an **Override**: Andreas or Thomas (`tracker.toml`); any other name in
those markers is refused.

**Override** (tracker term, not a **correction**):
The marker `[override: <decider> <date> "<their words>"]` with which a **decider** lifts the **gate** for one
ticket; it exists only in the decider's own words, and agents never write one.

**Plain task**:
A task entry that was not cut from a spec; it carries no **status marker**, and the spawn guard refuses it as the
target of a `Ticket:` line.

**Spec tracker**:
A parent entry that tracks the tickets cut from one spec; it carries no **status marker** and does not repeat the
state of its children.
