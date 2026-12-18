# Review T-111: remove files from a started batch

Source `andreas` at `4beb8e8` (commits `41034dc`, `e24d3a9`, `4beb8e8`); spec `docs/Remove_Files.md`. Code review
2026-12-17 on two axes (standards, spec), each in a fresh context.

## Standards

| Finding | Outcome |
|---|---|
| The live status loaded every marked file to count them | Fixed: a `count` query (`marked_file_count`) |
| `Data_Model.md` diagram title still v54 | Fixed |
| Config comment of `storage.delete_retry_seconds` did not name its second use | Fixed in `config/*.yaml` |
| Duplicated request code in `lib/api.ts` | Fixed: one helper `postRefusable` |
| Deleting files of a batch repeated `delete_files` | Fixed: `delete_files` takes the keys and the jobs to wait for |
| `release_deletions` locked every held row | Fixed: only rows that wait for an ended job |
| The "n Dateien gelöscht" notice asked on every status and lost an earlier deletion | Fixed |
| Unclear names (`_refuse`, `MARKED`) | Fixed |
| The rule "a marked file's other changes wait" is written in four places; `pages` and `to_mark` travel together | Left: judgement calls |

## Spec

| Finding | Outcome |
|---|---|
| Irrelevant pages beside a removed page showed as open pages (their border jobs went and were not planned again) | Fixed; the parametrised test now checks `pages_open` |
| The "deleted" notice was lost on a change of page | Fixed: kept by the shell |
| A late preview replaced a dialog opened for another row | Fixed |
| An unreadable started file vanished from the list before the engine deleted it | Fixed: it shows until it is gone |
| Pages of a file still being split that move up were read in the same run | Fixed after Andreas's decision (2026-12-17: "id wait  for the next start again"): `FILE.pages_to_read` |
| A file kept between applying and the engine's turn still counts in "n Dateien gelöscht" | Left: rare, the notice only miscounts |
| Events `files_marked_for_removal` and `files_kept` beyond the spec | Left: they start nothing |

Checks before the push: `scripts/checks.sh` green; backend 625 passed, 1 skipped; frontend 358; e2e 70 (before the last,
backend-only commit); migration up, down and `alembic check`.
