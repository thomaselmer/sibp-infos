# Code review: T-108, uploads as their own rows

Date: 2026-12-15. Two axes, run separately (skill `code-review`). Source: `31a5146..2f02cfd` (reviewed), documents
`c3bfe5e`; fixes `0e0fbe1` (source) and `275debe` (documents), checked against the findings by reading the diff. Tests at
`0e0fbe1`: backend 552 passed, 1 skipped; frontend 252 passed, type check clean. Spec: `docs/Remove_Files.md`, ticket
T-108 and "Uploads". All six criteria met.

## Standards

| # | Finding | Outcome |
|---|---|---|
| S1 | `Data_Model.html` terms: FILE as "Datei (ein Upload)", no UPLOAD | Fixed |
| S2 | `Architecture.md` silent on the upload object | Fixed (html v49) |
| S3 | `remove_abandoned_uploads` deletes files beside `_remove_empty_uploads` | Fixed (`remove_abandoned_files`); older names such as `reserve_uploads` kept |
| S4 | `acrossBatches` adds up the fields of `holding()` by hand | Fixed |
| S5 | Arriving uploads searched in the tree for every file | Fixed (map built once per load) |
| S6 | Kind `upload` tested twice for the label | Fixed |
| S7 | `tree_files` without types, `files` holding pairs | Fixed |
| S8 | `drop()` in the tests repeats the `/uploads` request of `test_uploads.py` | Kept: the helper is local to the new tests |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | Two simultaneous drops deadlock when one continues a broken-off file the other clears (reproduced) | Fixed: one lock per project first |
| P2 | A cleared newest upload leaves its number free, since the new one is numbered before the clearing | Kept: ends with T-104, which stops the clearing |
| P3 | Files from before source `6ac4125` (2026-11-23) have times of their own, so one request may become several uploads | Kept: old files only |
| P4 | Arriving and newest uploads open by themselves, not in the spec | Kept: without it new files are hidden one level deeper |
| — | Tests missing: one upload in two places, migration with pending files and the edge of the gap | Added |
