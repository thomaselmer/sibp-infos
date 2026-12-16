"""Tests for `task.py close`, run as a subprocess in a fixture git repository on branch `tracker` (W-87, W-117).

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import datetime
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import TRACKER, add_tracker, git, write_config, write_file  # noqa: E402

TASK = os.path.join(TRACKER, "task.py")
TODAY = datetime.date.today().isoformat()


def task_file(in_progress=(), open_=(), blocked=(), done=()):
    """A TASKS.md text with the given entry lines (each may hold indented lines after a newline) per section."""
    def body(lines):
        return "".join(line + "\n" for line in lines)
    return ("# Tasks\n\nDone keeps the last 10 entries.\n\n## In progress\n" + body(in_progress)
            + "\n## Blocked\n" + body(blocked) + "\n## Open\n" + body(open_) + "\n## Done\n" + body(done))


HISTORY_HEAD = "# Done history\n\nOlder Done entries, newest first.\n\n"
NEW_HISTORY = ("# Done history — ws\n\nDone entries moved out of `TASKS.md` once it holds more than 10, newest first "
               "(W-56). History only: read it when\nneeded, not at session start.\n\n")


class TaskRepo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        git(self.root, "init", "-q", "-b", "tracker")   # the checkout is its own tracker folder (W-117)
        write_config(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        write_file(self.root, rel, text)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def commit(self, *rels):
        git(self.root, "add", *(rels or ("-A",)))
        git(self.root, "commit", "-q", "-m", "fixture")

    def run_task(self, *args):
        return subprocess.run([sys.executable, TASK, "--root", self.root, *args], capture_output=True, text=True,
                              timeout=30)


class Close(TaskRepo):
    def test_a_quoted_marker_in_the_outcome_goes_into_backticks(self):  # W-126 review P6
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-3 Build", "- [ ] W-4 Also"]))
        self.commit()
        r = self.run_task("close", "W-3", 'fixed "[status: bogus]"', "--also", "W-4", 'and "[route: x]"')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(done=[
            f'- [x] W-3 Build — done {TODAY} — fixed "`[status: bogus]`"',
            f'- [x] W-4 Also — done {TODAY} — and "`[route: x]`"']))

    def test_a_done_line_of_341_characters_is_saved_with_a_warning(self):  # W-108 scenario 1
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-3 Build"]))
        self.commit()
        head = f"- [x] W-3 Build — done {TODAY} — "
        outcome = "x" * (341 - len(head))
        r = self.run_task("close", "W-3", outcome)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(done=[head + outcome]))
        self.assertIn("warning: W-3: the line at TASKS.md:12 has 341 characters", r.stdout)
        self.assertNotIn("warning", git(self.root, "log", "-1", "--format=%B").stdout)

    def test_in_progress_entry_becomes_the_top_done_line(self):
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-3 Build the thing — started 2026-12-01"],
                                         done=["- [x] W-2 Older — done 2026-11-30 — fine"]))
        self.commit()
        r = self.run_task("close", "W-3", "built and accepted")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(
            done=[f"- [x] W-3 Build the thing — done {TODAY} — built and accepted",
                  "- [x] W-2 Older — done 2026-11-30 — fine"]))

    def test_open_and_blocked_entries_close_together_with_their_indented_lines(self):
        self.write("TASKS.md", task_file(
            open_=["- [ ] W-5 Fix the guard\n  Grilled (Andreas 2026-12-01): yes", "- [ ] W-6 Untouched"],
            blocked=["- [ ] W-4 Wait for it\n  Blocked by: W-1"]))
        self.commit()
        r = self.run_task("close", "W-5", "fixed", "--also", "W-4", "dropped in W-5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(
            open_=["- [ ] W-6 Untouched"],
            done=[f"- [x] W-5 Fix the guard — done {TODAY} — fixed\n  Grilled (Andreas 2026-12-01): yes",
                  f"- [x] W-4 Wait for it — done {TODAY} — dropped in W-5\n  Blocked by: W-1"]))

    def test_done_entries_beyond_ten_move_to_the_top_of_the_history_in_order(self):
        done = [f"- [x] W-{n} Old {n} — done 2026-11-{n:02d} — ok" for n in range(20, 10, -1)]  # W-20 … W-11
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-30 New"], done=done[:9] + [done[9] + "\n  note"]))
        self.write("TASKS_Done.md", HISTORY_HEAD + "- [x] W-10 Older — done 2026-11-01 — ok\n")
        self.commit()
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-30 New", "- [ ] W-31 Extra"],
                                         done=done[:9] + [done[9] + "\n  note"]))
        self.commit()
        r = self.run_task("close", "W-30", "done", "--also", "W-31", "too")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(
            done=[f"- [x] W-30 New — done {TODAY} — done", f"- [x] W-31 Extra — done {TODAY} — too"] + done[:8]))
        self.assertEqual(self.read("TASKS_Done.md"), HISTORY_HEAD + done[8] + "\n" + done[9] + "\n  note\n"
                         + "- [x] W-10 Older — done 2026-11-01 — ok\n")
        self.assertIn("moved W-12 to TASKS_Done.md", r.stdout)

    def test_first_overflow_creates_the_history(self):
        done = [f"- [x] W-{n} Old {n} — done 2026-11-{n:02d} — ok" for n in range(20, 10, -1)]
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-30 New"], done=done))
        self.commit()
        r = self.run_task("close", "W-30", "done")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS_Done.md"), NEW_HISTORY + done[9] + "\n")


class CloseClearsBlockedBy(TaskRepo):
    """W-99: closing a task clears its ID from the `Blocked by` of every open entry of the file, in the same commit."""

    def test_last_blocker_drops_the_list_in_the_same_commit(self):
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-3 Blocker — started 2026-12-01"],
                                         open_=["- [ ] W-4 Waits (note) — Blocked by: W-3"]))
        self.commit()
        r = self.run_task("close", "W-3", "done")
        self.assertEqual(r.returncode, 0, r.stderr)
        expected = task_file(open_=["- [ ] W-4 Waits (note)"], done=[f"- [x] W-3 Blocker — done {TODAY} — done"])
        self.assertEqual(self.read("TASKS.md"), expected)
        self.assertEqual(git(self.root, "show", "HEAD:TASKS.md").stdout, expected)
        self.assertIn("cleared W-3 from Blocked by of W-4", r.stdout)

    def test_one_of_several_blockers_leaves_the_rest_joined_by_commas(self):
        self.write("TASKS.md", task_file(
            in_progress=["- [ ] W-3 Blocker"],
            open_=["- [ ] W-4 Waits — Blocked by: W-1, W-3 & W-2", "- [ ] W-5 Also — Blocked by: W-3 and a note",
                   "- [ ] W-1 One", "- [ ] W-2 Two"]))
        self.commit()
        r = self.run_task("close", "W-3", "done")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(
            open_=["- [ ] W-4 Waits — Blocked by: W-1, W-2", "- [ ] W-5 Also — Blocked by: a note",
                   "- [ ] W-1 One", "- [ ] W-2 Two"],
            done=[f"- [x] W-3 Blocker — done {TODAY} — done"]))
        self.assertIn("cleared W-3 from Blocked by of W-4, W-5", r.stdout)

    def test_indented_list_line_alone_is_dropped_and_other_text_kept(self):
        self.write("TASKS.md", task_file(
            in_progress=["- [ ] W-3 Blocker"],
            blocked=["- [ ] W-4 Waits\n  Blocked by: W-3\n  Next: go"],
            open_=["- [ ] W-5 Also\n  Waits for the guard; Blocked by: W-3"]))
        self.commit()
        r = self.run_task("close", "W-3", "done")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(
            blocked=["- [ ] W-4 Waits\n  Next: go"], open_=["- [ ] W-5 Also\n  Waits for the guard"],
            done=[f"- [x] W-3 Blocker — done {TODAY} — done"]))

    def test_a_spaced_hyphen_or_colon_before_an_emptied_list_goes_with_it(self):
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-3 Blocker"],
                                         open_=["- [ ] W-4 Waits - Blocked by: W-3",
                                                "- [ ] W-5 Also: Blocked by: W-3"]))
        self.commit()
        r = self.run_task("close", "W-3", "done")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("TASKS.md"), task_file(open_=["- [ ] W-4 Waits", "- [ ] W-5 Also"],
                                                          done=[f"- [x] W-3 Blocker — done {TODAY} — done"]))

    def test_done_entries_keep_their_lists(self):
        old = "- [x] W-1 Old — done 2026-11-30 — ok — Blocked by: W-3"
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-3 Blocker", "- [ ] W-4 Closed too — Blocked by: W-3"],
                                         open_=["- [ ] W-5 Waits — Blocked by: W-3"], done=[old]))
        self.commit()
        self.write("TASKS.md", task_file(in_progress=["- [ ] W-3 Blocker", "- [ ] W-4 Closed too — Blocked by: W-3"],
                                         open_=["- [ ] W-6 Their new one", "- [ ] W-5 Waits — Blocked by: W-3"],
                                         done=[old]))
        self.commit()
        r = self.run_task("close", "W-3", "done", "--also", "W-4", "dropped")
        self.assertEqual(r.returncode, 0, r.stderr)
        done = [f"- [x] W-3 Blocker — done {TODAY} — done",
                f"- [x] W-4 Closed too — Blocked by: W-3 — done {TODAY} — dropped", old]
        self.assertEqual(self.read("TASKS.md"), task_file(open_=["- [ ] W-6 Their new one", "- [ ] W-5 Waits"],
                                                          done=done))
        self.assertEqual(git(self.root, "show", "HEAD:TASKS.md").stdout, self.read("TASKS.md"))
        self.assertIn("cleared W-3 from Blocked by of W-5", r.stdout)

class CloseRefuses(TaskRepo):
    def setUp(self):
        super().setUp()
        self.text = task_file(in_progress=["- [ ] W-3 Build"], done=["- [x] W-2 Older — done 2026-11-30 — fine"])
        self.write("TASKS.md", self.text)
        self.write("TASKS_Done.md", HISTORY_HEAD)
        self.commit()

    def assert_refused(self, r, words):
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(words, r.stderr)
        self.assertTrue(r.stderr.startswith("task: "), r.stderr)
        self.assertEqual(self.read("TASKS.md"), self.text)
        self.assertEqual(self.read("TASKS_Done.md"), HISTORY_HEAD)
        self.assertEqual(git(self.root, "diff", "--cached", "--name-only").stdout, "")

    def blocked(self, *open_):
        """The fixture with open entries `open_` (W-99)."""
        self.text = task_file(in_progress=["- [ ] W-3 Build"], open_=list(open_),
                              done=["- [x] W-2 Older — done 2026-11-30 — fine"])
        self.write("TASKS.md", self.text)
        self.commit()

    def test_a_refused_close_leaves_the_blocked_by_lists(self):
        self.blocked("- [ ] W-4 Waits — Blocked by: W-3")
        self.assert_refused(self.run_task("close", "W-3", "x", "--also", "W-9", "y"), "W-9: no entry")

    def test_unknown_id(self):
        self.assert_refused(self.run_task("close", "W-9", "x"), "W-9: no entry")

    def test_done_id(self):
        self.assert_refused(self.run_task("close", "W-2", "x"), "W-2 is already done")

    def test_unknown_also_id_closes_nothing(self):
        self.assert_refused(self.run_task("close", "W-3", "x", "--also", "W-9", "y"), "W-9: no entry")

    def test_an_id_named_twice(self):
        self.assert_refused(self.run_task("close", "W-3", "a", "--also", "W-3", "b"), "W-3 named more than once")

    def test_a_folder_git_cannot_read_is_refused_before_any_write(self):
        # The commit needs git: take it away.
        os.rename(os.path.join(self.root, ".git"), os.path.join(self.root, "git-away"))
        r = self.run_task("close", "W-3", "x")
        os.rename(os.path.join(self.root, "git-away"), os.path.join(self.root, ".git"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("no branch tracker", r.stderr)
        self.assertEqual(self.read("TASKS.md"), self.text)
        self.assertEqual(self.read("TASKS_Done.md"), HISTORY_HEAD)

    def test_a_failed_commit_changes_nothing(self):
        write_file(self.root, ".git/index.lock", "")
        self.assert_refused(self.run_task("close", "W-3", "x"), "git could not commit the change")

    def test_more_than_ten_closes_at_once(self):
        entries = [f"- [ ] W-{n} Task {n}" for n in range(10, 21)]
        self.text = task_file(open_=entries)
        self.write("TASKS.md", self.text)
        self.commit()
        also = [arg for n in range(11, 21) for arg in ("--also", f"W-{n}", "ok")]
        self.assert_refused(self.run_task("close", "W-10", "ok", *also), "close at most 10 at once")

    def test_multi_line_outcome(self):
        self.assert_refused(self.run_task("close", "W-3", "a\nb"), "one non-empty line")

    def test_file_changed_while_closing(self):
        import task
        original = task.close_file
        other = self.text.replace("## Open\n", "## Open\n- [ ] W-7 Another session's entry\n")

        def close_then_other_session_writes(*args):
            result = original(*args)
            self.write("TASKS.md", other)
            return result

        task.close_file = close_then_other_session_writes
        try:
            code = task.main(["--root", self.root, "close", "W-3", "x"])
        finally:
            task.close_file = original
        self.assertEqual(code, 1)
        self.assertEqual(self.read("TASKS.md"), other)
        self.assertEqual(self.read("TASKS_Done.md"), HISTORY_HEAD)


class Projects(TaskRepo):
    def test_project_id_needs_the_project_when_several_carry_it(self):
        for p in ("a", "b"):
            self.write(f"projects/{p}/TASKS.md", task_file(in_progress=[f"- [ ] T-1 Task of {p}"]))
        self.commit()
        r = self.run_task("close", "T-1", "x")
        self.assertEqual(r.returncode, 1)
        self.assertIn("pass --project", r.stderr)
        for p in ("a", "b"):
            self.assertEqual(self.read(f"projects/{p}/TASKS.md"), task_file(in_progress=[f"- [ ] T-1 Task of {p}"]))
        r = self.run_task("--project", "b", "close", "T-1", "done")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("projects/b/TASKS.md"),
                         task_file(done=[f"- [x] T-1 Task of b — done {TODAY} — done"]))
        self.assertEqual(self.read("projects/a/TASKS.md"), task_file(in_progress=["- [ ] T-1 Task of a"]))

    def test_project_with_a_trailing_slash_or_unknown(self):
        for p in ("a", "b"):
            self.write(f"projects/{p}/TASKS.md", task_file(in_progress=[f"- [ ] T-1 Task of {p}"]))
        self.commit()
        r = self.run_task("--project", "zz", "close", "T-1", "x")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr, "task: T-1: no entry in project zz\n")
        r = self.run_task("--project", "a/", "close", "T-1", "done")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(self.root, "show", "HEAD:projects/a/TASKS.md").stdout,
                         task_file(done=[f"- [x] T-1 Task of a — done {TODAY} — done"]))


class TrackerFolder(TaskRepo):
    """W-109: with a worktree on branch `tracker`, task.py works on that folder's task files from any checkout."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = os.path.realpath(self._tmp.name)
        self.root = os.path.join(base, "ws")
        os.makedirs(self.root)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.name", "t")
        git(self.root, "config", "user.email", "t@example.invalid")
        write_config(self.root)
        self.write("TASKS.md", task_file(open_=["- [ ] W-1 Stale copy in the checkout"]))
        self.commit()
        self.tracker = add_tracker(self.root, os.path.join(base, "ws-tracker"))
        write_file(self.tracker, "TASKS.md", task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01"]))
        git(self.tracker, "add", "TASKS.md")
        git(self.tracker, "commit", "-q", "-m", "tracker")
        self.start = git(self.tracker, "rev-parse", "HEAD").stdout.strip()
        self.side = os.path.join(base, "ws-side")
        git(self.root, "worktree", "add", "-q", "-b", "side", self.side)

    def test_close_writes_and_commits_in_the_tracker_from_any_checkout(self):
        closed = task_file(done=[f"- [x] W-1 Build — done {TODAY} — built"])
        for where in (self.root, self.side):
            with self.subTest(where=where):
                git(self.tracker, "reset", "-q", "--hard", self.start)
                r = subprocess.run([sys.executable, TASK, "--root", where, "close", "W-1", "built"],
                                   capture_output=True, text=True, timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr)
                with open(os.path.join(self.tracker, "TASKS.md"), encoding="utf-8") as f:
                    self.assertEqual(f.read(), closed)
                self.assertEqual(git(self.tracker, "show", "HEAD:TASKS.md").stdout, closed)
                self.assertEqual(self.read("TASKS.md"), task_file(open_=["- [ ] W-1 Stale copy in the checkout"]))
                self.assertEqual(git(self.root, "status", "--porcelain").stdout, "")

    def test_a_repository_without_a_tracker_branch_is_refused_and_nothing_changes(self):
        """W-117: the old layout (task files on the working branch, staged by entry) is gone."""
        repo = os.path.join(os.path.realpath(self._tmp.name), "old")
        os.makedirs(repo)
        git(repo, "init", "-q", "-b", "main")
        write_config(repo)
        before = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01"])
        write_file(repo, "TASKS.md", before)
        r = subprocess.run([sys.executable, TASK, "--root", repo, "close", "W-1", "built"], capture_output=True,
                           text=True, timeout=30)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no branch tracker", r.stderr)
        with open(os.path.join(repo, "TASKS.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), before)


if __name__ == "__main__":
    unittest.main()
