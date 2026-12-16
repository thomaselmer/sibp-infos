# Code review: T-110, remove what is not started

Date: 2026-12-16. Two axes, run separately (skill `code-review`). Source: `0d98064..bbac88e` (reviewed), fixes
`bbac88e..3cae500`, checked by a fresh reviewer; its findings fixed in `3cae500..85007b2`, checked by reading the diff
and the phone screenshot. Documents: Data_Model v54, Architecture v52. `scripts/checks.sh` green at `85007b2` (unit 245,
integration 346 passed and 1 skipped, frontend 332), whole Playwright suite 70 passed. Seen in a browser on the local
e2e stack at 360 to 1280 px. Spec: `docs/Remove_Files.md`, ticket T-110. All eight criteria met.

## Standards

| # | Finding | Outcome |
|---|---|---|
| S1 | The removal's event was stored unprocessed, so the project showed "läuft" until the orchestrator took it | Fixed: stored as processed |
| S2 | Version line of `Architecture.md` outdated | Fixed |
| S3 | `attempts` of a deletion counted, never read | Removed |
| S4 | `delete` of the file store without a production caller | Removed |
| S5 | `complete_upload` deleted an unreadable file without the project lock the docstring promises | Fixed: takes it first |
| S6 | `delete_all` and `delete_project` duplicated; the second ignored failures | Fixed: one helper, failures raise |

## Spec

| # | Finding | Outcome |
|---|---|---|
| P1 | A browser waking after the removal could still send the file with its signed URL; it stayed in the store | Fixed: deleted once more after the URL has expired. Left: a transfer begun just before and ended after that (open point in `Architecture.md`) |
| P2 | A new end-to-end test, though the spec says none | Decided (Andreas, 2026-12-16): "they can stay". Two by now: the menu by keyboard and on a phone, and the list's layout |
| P3 | 861 to 1100 px: upload time hidden | Fixed: time and status stand under the file name there |
| P4 | Broken-off files go without a question already now | Decided (Andreas, 2026-12-16): "yes but they are not removed silently". The removal shows "n Dateien entfernt"; a new upload still clears broken-off files without a message until T-104 |
| P5 | Same as S1 | Fixed |
| P6 | The event called an upload removed as a whole when its last file went, and named only its reusable number | Fixed: `emptied_uploads` with id and number, "no file of it was left" |
| P7 | "alive" and "gone" reports could deadlock with a removal | Fixed: one lock order, proven by a test |
| P8 | No busy state for broken-off files; a second click reported a failure | Fixed |
| P9 | Wrapped summary began with "·" and stood under the arrow | Fixed |
| P10 | The refused window still asked its question | Fixed: "Entfernen nicht möglich" |
| P11 | Plural for a single file | Fixed |
| P12 | Status pills on the phone are indented further than the names of files not started | Not changed, older than T-110 |

## Check of the fixes

| # | Finding | Outcome |
|---|---|---|
| N1 | Rows stayed busy when the list could not be loaded again | Fixed: removed files leave the list at once |
| N2 | Phone: long counts ran into the number of pages | Fixed: number and menu beside the first line of the name |
| N3 | Focus jumped away from a menu opened meanwhile | Fixed |
| N4 | One test did not prove the order of locks, one was slow and proved little | Fixed |

## Noted, not part of T-110

- Waiting changes (classification, borders) are events without a handler too and can show "läuft" the same way.
- Long German words break without a hyphen on the phone.
- On the phone a batch with one upload shows no upload time, as before.
- Border test B5 failed once in the Playwright suite on a busy machine, not again since; cause unknown.
