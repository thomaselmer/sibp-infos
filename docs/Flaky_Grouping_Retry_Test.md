# Flaky tests: grouping retry and pool semaphore (T-72)

Bug diagnosis ticket, 2026-12-07. Written for a fresh session; use the `diagnosing-bugs` skill.

## Symptom
`backend/tests/integration/test_document_grouping.py::test_one_retry_recovers_grouping_with_a_distant_ingest_failure[assemble_document]`
(in the source submodule) sometimes fails with `AssertionError: condition not reached in time`.

## What is known
- The test comes from T-52 (source commit `0301dad`, "Retry failed grouping in incomplete batches"). It has two waits:
  first up to 15 s until one ingest failed, 7 pages are read and a failed `assemble_document` job with more than one
  page target exists (`failed()`); then, after one `POST /runs`, up to 12 s until 7 assemblies are done
  (`complete()`).
- Observed on 2026-12-07, each run alone with its own database and Redis (see "Reproduce"):
  - before T-53 (source `550b15d`): 1 passed, 2 failed of 3 runs; both failures ran out the **first** wait (15 s);
  - on T-53 (source `2f2d4d9`): 5 of 5 passed, 4.4–5.5 s each;
  - on T-53 + T-63 (source `fa7a518`): failed once in a full-suite run, passed 3 of 3 alone (T-63 session).
- So the failure is older than T-53 and depends on timing. Where the race is has not been looked at.

## Not yet known (do not assume)
- Why the first wait sometimes never sees a failed multi-page assembly: whether the pages in question are then
  assembled one by one, whether the failed job has a single target, or whether the condition is reached and missed.
- Whether the product behaviour (retrying failed grouping in incomplete batches) is affected, or only the test.

## Reproduce
In a worktree of the source submodule, with a test database and Redis database no other session uses (other
sessions run their tests in parallel; a shared Redis test database makes them take each other's jobs):

```
docker exec paragraph82b-db-1 createdb -U app app_t72
cd backend
for i in $(seq 10); do
  DATABASE_NAME=app_t72 P82B_TEST_REDIS_DB=<free db> uv run pytest -q \
    tests/integration/test_document_grouping.py -k "distant_ingest_failure and assemble_document" --durations=1
done
```

If it does not fail on the current state, check out `550b15d`, where it failed 2 of 3 runs.

## Also flaky: pool semaphore heartbeat (added 2026-12-08, T-54 retro)
`backend/tests/integration/test_pool.py::test_semaphore_heartbeat_keeps_the_slot` failed once in a full-suite run on
source `4b5a137` and passed 3 of 3 runs alone (own database and Redis database). Nothing else is known; diagnose it
the same way.

## Done when
- For each test, the cause is found and written down in this file (evidence, not a guess).
- If the test is at fault: it waits on what the product guarantees, and passes 20 of 20 runs alone and in the full
  suite. If the product is at fault: a failing test shows it first, then the fix.
- No longer time limits as the fix, unless the diagnosis shows the work really needs more time.

## Also flaky: seen during T-89 to T-95 (added 2026-12-14, slice review sorting, Andreas "ok, continue")
Each failed once in a full-suite or full parallel run and passed when run again or alone; diagnose them the same way:
- `backend/tests/integration/test_end_to_end.py::test_tokens_of_a_result_too_late_count_as_wasted` (T-91 build)
- `backend/tests/integration/test_ocr.py::test_start_run_retries_pages_whose_reading_failed` (T-95 review fixes)
- `test_one_retry_recovers_grouping_with_a_distant_ingest_failure[assemble_document]` again (T-90 build, T-91 build)
- frontend: the stepper test in `app/verarbeitung/page.test.tsx` and one upload-tree test in
  `app/unterlagen/uploads.test.tsx` time out under load in full parallel runs (slice review fixes)
