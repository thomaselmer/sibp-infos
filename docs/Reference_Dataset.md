# Reference dataset format

One UTF-8 CSV file represents one project, with a header and one row per page. Real reference datasets stay outside
Git. The converter emits these fields:

| Field | Meaning |
|---|---|
| `file_hash` | SHA-256 hex digest of the uploaded file contents |
| `page_index` | Zero-based page index within that file |
| `classification` | Expected page classification: `process`, `keep`, or `discard` |
| `document_key` | Opaque key shared by pages in a known reference document; empty if unknown |

The key `(file_hash, page_index)` identifies a page only when the file content is unique in the project and the
reference. Ambiguous files, unmatched files and files outside mapped type folders are reported and not measured.
The converter takes page indexes from the uploaded pages in the application export (below). Regenerate the
reference after new pages arrive. Where the export holds a user's correction for a page, the correction wins over the
folder's classification (I-2 round 3). A correction on a page the converter cannot place (unmatched or unmapped
file, a file uploaded twice or on the share twice) is listed under `corrections_not_in_reference` by page id. When a
file in a document is missing or incomplete, its remaining pages have no document key, so a partial document is not
reported as an exact grouping.
The converter uses a type folder and its first child folder as a document key. A file directly in the type folder is
a document only when `loose_files_as_documents` in `types.csv` says so. Nested files below a document folder share
that document key. `types.csv` is UTF-8 with `folder`, `classification`, `document_type` and
`loose_files_as_documents` columns.

## Application export (T-65)

`python -m app.tools.export_reference "<project>" <file>` writes one project in this format, extended by fields the
application knows (spec: `docs/Reference_Export.md`). Columns, in this order:

| Field | Meaning |
|---|---|
| `file_hash`, `page_index` | As above |
| `classification` | The user's correction where there is one, otherwise the suggestion; empty for a page not read yet |
| `document_key` | The application's id of the document the page is in, as the effective borders form it (the user's applied border where there is one, else the app's, T-55); empty for a page in no document |
| `page_id` | The application's id of the page |
| `suggestion`, `suggestion_model` | The page's current suggestion and the model that made it; empty if not read |
| `correction` | The user's choice; empty if none |
| `suggested_document` | The document as the app's borders alone form it, whatever the user changed: the id of its first page; empty for a page in no document |
| `file_id`, `file_page_count` | The application's id of the file and its page count |

**Limit of `classification`:** for an uncorrected page it is the unchecked suggestion, not a known value. The export
alone is therefore a reference only for a project whose pages were all reviewed. For the golden project the reference
stays the converter's output with the corrections on top. A per-page "reviewed" mark is T-73. The same holds for
`document_key`: where the user changed no border, it is the app's unchecked document.

The export runs only where `tuning_with_corrections` is on and the project agrees; it never overwrites a file. It
writes no user names, file names, paths or texts. Pages of files without a content hash are left out, and the
command reports their number.

### How the side tools read the export (T-66)

| Field | Converter | Compare |
|---|---|---|
| `file_hash`, `page_index` | Match pages to golden files | Match pages to the reference |
| `correction` | Wins over the folder's classification in the reference | Ignored: it never changes the measure |
| `suggestion` | Not used | The measured classification; empty counts as wrong |
| `suggestion_model` | Not used | Listed as the models measured (empty: `unknown`) |
| `suggested_document` | Not used | The measured document of the page |
| `file_id`, `file_page_count` | Find duplicate uploads and incomplete documents | Find duplicate uploads |
| `page_id` | Names corrected pages that do not reach the reference | Not used |
| `classification`, `document_key` | Not used | Not used |

A file without all export columns is refused, so a reference is never taken for an export.
