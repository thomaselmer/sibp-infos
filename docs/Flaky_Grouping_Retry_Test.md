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

## Diagnosis (2026-12-15)
Measured on source `848ee0b`, with an own test database and Redis database and a probe that dumped every job at the
end of each wait. Load means burner processes on the same CPU as the tests.

**The development machine's clock jumps.** Under WSL the wall clock steps back by about 390 ms and then 470 ms, every
30 s (16 steps in 4 minutes, measured against the monotonic clock). `systemd-timesyncd` reports an offset of −473 ms
at each 32 s poll. Why the clock runs fast between the polls has not been looked at.

| Test | Cause, with evidence | At fault | Fix |
|---|---|---|---|
| grouping retry `[assemble_document]` | The first wait ended when *one* multi-page assembly had failed for good; others were still on their last attempt. The run consumed then retries only what has failed, so those failed afterwards and stayed at 6 of 7. Seen in all 3 captured red runs; 9 of 10 red with the later attempts slowed down. | test | waits until no border or assembly job is open |
| `test_start_run_retries_pages_whose_reading_failed` | The new `ocr_page` job was created after a clock step and got an earlier `created_at` than the failed job it replaced, so the failed job counted as the latest although the page had been read. | **product** | `created_at` of a project's jobs always increases (engine) |
| `test_tokens_of_a_result_too_late_count_as_wasted` | The read (1.5 s) ended before the reaping (after 1.2 s, lease 1 s) when the event loop stalled; red 1 of 10 under load. | test | the read ends only after the lease was reaped |
| `test_semaphore_heartbeat_keeps_the_slot` | 20 ms of margin before the extended lease ran out; red 1 of 300 under load. | test | extends by a long lease, then waits beyond the first |
| `test_delayed_job_waits_and_keeps_priority` (T-56 review) | A clock step during the 0.6 s wait: Redis uses the same clock, so the 500 ms delay was not over. Red 2 of 100, 29 s apart. | test | waits until the job is ready |
| stepper test in `page.test.tsx` | The loading skeleton of the document list is a progress bar too and was counted while the list loaded. | test | counts the bars inside the stepper |
| five tests in `lib/upload.test.ts` (new) | Fixed waits of 30–50 ms taken for "the transfer is under way", and a report counted on arrival instead of on sending. | test | act when the transfer reaches storage; count what is sent |

**Product effect of the clock step.** A page, border or assembly tried again across a step stayed shown as failed, and
the next run did it again. The same holds for any correction of the server's clock. A failing engine test
(`test_a_job_created_after_the_clock_stepped_back_is_the_latest`, also after a takeover) came before the fix.

**Not reproduced.**
- The stepper test running into a *timeout*, as first noted: under load it failed at once on the number of bars (4
  instead of 3), the cause in the table. A timeout was not seen.
- The first wait of the grouping test running out (noted on 2026-12-07): 25 runs at `550b15d` gave 2 failures, both in
  the second wait with the cause above.
- The upload-tree test running into its timeout: under heavy load the slowest test took 2.7 s of the 5 s allowed.
  Nothing was changed for it.

**Still on the wall clock, not changed.** User events are consumed in `created_at` order; two events recorded within
one step (under a second) could change places, and the start time shown for a run comes from the latest start event by
`created_at`. After a step a job's `finished_at` can lie before its `created_at`; nothing compares the two.

**Checked after the fixes.** The repaired backend tests 20 of 20 runs; the full backend suite 3 of 3 (531 passed,
1 skipped, 8 min each, so not 20 times); the frontend suite 3 of 3 (210 passed) and the two repaired files 4 of 4 under
heavy load.

## Review (2026-12-15)
Branch `andreas-t72` against `andreas`, source `0f0a81d` (with `andreas` at `4aea9ec` merged in). No rule violated, no
blocking finding; the wording above was corrected. Left as they are: `max(created_at)` reads all jobs of a project
once per engine load; a stall of over 500 ms can still fail the delayed-job test; a clock step back within the 80 ms
of the semaphore test could hide a broken extension; names and small repetitions in test helpers.

## Lease and slot tests in `test_pool.py` (2026-12-15)
`test_a_slot_lost_during_the_call_is_taken_back` failed once in a full run during T-56/T-57 and passed on the rerun
(reported by that session, passed on by Andreas). Its own failure was not captured; the cause follows from its
timing: the slot taken back at about 60 ms ran out again at 90 ms and the test looked at 80 ms. Looking 15 ms later
failed 149 of 150 runs.

The other tests with such margins, 150 runs each: without load `test_a_worker_that_lost_its_lease_cannot_touch_the_next_attempt`
failed once; under load it failed once, `test_a_slot_lost_to_another_call_is_reported_once_and_not_taken_later` four
times and `test_semaphore_limits_slots_and_frees_expired_ones` once. `test_heartbeat_keeps_the_lease`,
`test_expired_lease_is_reaped_with_its_result_and_cannot_be_completed` and
`test_a_held_slot_is_kept_alive_while_the_call_runs` did not fail but had the same margins.

None of the seven depends any more on looking just before or after a lease ends: they wait until it has ended, take it
away themselves, or wait for the extension. 1050 of 1050 runs passed, without and under load. Each still fails when
the behaviour it guards is broken (nine mutations). Tests only, no product fault.

Review (source `ddffe20`): the kept-alive test passed after a single extension, so a heartbeat that stops early went
unnoticed; fixed in the following source commit (three extensions expected), then `test_pool.py` 20 of 20 runs. Left: a
clock step between `push` and the directly following `take` can still fail a test of this file (about one Redis round
trip wide).
