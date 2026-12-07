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
The current converter takes page indexes from the uploaded pages in the conversion dump. Regenerate the reference
after new pages arrive. When a file in a document is missing or incomplete, its remaining pages have no document
key, so a partial document is not reported as an exact grouping.
The converter uses a type folder and its first child folder as a document key. A file directly in the type folder is
a document only when `loose_files_as_documents` in `types.csv` says so. Nested files below a document folder share
that document key. `types.csv` is UTF-8 with `folder`, `classification`, `document_type` and
`loose_files_as_documents` columns.

The future application export (T-61) adds the application's page identity, suggestion, correction and model or
version. These fields are not yet emitted by the converter; their exact representation belongs to that task.
