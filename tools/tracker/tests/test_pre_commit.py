"""Tests for `check_tasks.py --pre-commit`: staged TASKS.md files against HEAD in a fixture git repository.

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import (add_tracker, git, run_check, tasks, write_config,  # noqa: E402
                     write_file)


# The spec entries the tickets name (W-112): W-90 grilled, W-91 not; in the Done history, so line numbers hold.
SPEC_HISTORY = ("# Done history\n\n"
                "- [x] W-90 Spec [spec: grilled (reviewed, Andreas 2026-11-30)] — done 2026-12-01 — ok\n"
                "- [x] W-91 Draft [spec: new] — done 2026-12-01 — ok\n")
GRILLED_HISTORY = SPEC_HISTORY.replace("[spec: new]", "[spec: grilled (reviewed, Andreas 2026-12-01)]")


class Repo:
    def __init__(self, root, init=True):
        """A fixture repository at `root`: a new one (`git init`, identity, config), or with `init` False the
        existing checkout there (a linked worktree)."""
        self.root = root
        if not init:
            return
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        write_config(root)

    def git(self, *args):
        return git(self.root, *args)

    def write(self, rel, text):
        write_file(self.root, rel, text)

    def commit(self, message="c"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def stage(self):
        self.git("add", "-A")

    def pre_commit(self):
        r = run_check(self.root, "--pre-commit")
        return r.returncode, r.stdout + r.stderr


class PreCommitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(self._tmp.name)
        self.repo.write("TASKS_Done.md", SPEC_HISTORY)

    def tearDown(self):
        self._tmp.cleanup()

    def commit_tasks(self, *lines, rel="TASKS.md"):
        self.repo.write(rel, tasks(*lines))
        self.repo.commit()

    def stage_tasks(self, *lines, rel="TASKS.md"):
        self.repo.write(rel, tasks(*lines))
        self.repo.stage()

    def test_nothing_staged_passes_silently(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_unrelated_staged_file_passes(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.repo.write("notes.md", "x\n")
        self.repo.stage()
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_closing_a_blocker_without_clearing_the_edge_is_refused(self):
        self.commit_tasks("- [ ] T-1 First", "- [ ] T-2 Next \u2014 Blocked by: T-1")
        self.repo.write("TASKS.md", "# Tasks\n\n## In progress\n\n## Blocked\n\n## Open\n"
                        "- [ ] T-2 Next \u2014 Blocked by: T-1\n\n## Done\n"
                        "- [x] T-1 First \u2014 done 2026-12-01 \u2014 ok\n")
        self.repo.stage()
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1)
        self.assertIn("T-1", out)
        self.assertIn("Blocked by", out)

    def test_closing_a_blocker_and_clearing_the_edge_passes(self):
        self.commit_tasks("- [ ] T-1 First", "- [ ] T-2 Next \u2014 Blocked by: T-1")
        self.repo.write("TASKS.md", "# Tasks\n\n## In progress\n\n## Blocked\n\n## Open\n"
                        "- [ ] T-2 Next\n\n## Done\n- [x] T-1 First \u2014 done 2026-12-01 \u2014 ok\n")
        self.repo.stage()
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_forward_move_passes(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: new]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_commit_less_reviewed_or_accepted_marker_outside_done_is_refused(self):
        self.stage_tasks("- [ ] W-1 A — Spec: W-90 [status: reviewed docs/R.md 2026-11-30]",
                         "- [ ] W-2 B — Spec: W-90 [status: accepted Andreas 2026-11-30]")
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1)
        self.assertIn("[status: reviewed <review doc> <commit> <date>]", out)
        self.assertIn("[status: accepted Andreas <commit> <date>]", out)

    def test_reviewed_and_accepted_markers_naming_a_commit_pass(self):
        self.commit_tasks("- [ ] W-1 A — Spec: W-90 [status: ready]",
                          "- [ ] W-2 B — Spec: W-90 [status: reviewed docs/R.md 91101c3 2026-11-30]")
        self.stage_tasks("- [ ] W-1 A — Spec: W-90 [status: reviewed docs/R.md 91101c3 2026-11-30]",
                         "- [ ] W-2 B — Spec: W-90 [status: accepted Andreas 91101c3 2026-11-30]")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_backward_move_is_refused_with_reason(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: reviewed docs/R.md 2026-11-30]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("TASKS.md:", out)
        self.assertIn("W-1", out)
        self.assertIn("reviewed", out)
        self.assertIn("backward", out)

    def test_backward_move_with_override_passes(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: merged abc1234 b 2026-11-30]")
        self.stage_tasks('- [ ] W-1 Task — Spec: W-90 [status: ready] [override: Andreas 2026-12-01 "redo it"]')
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_same_status_is_no_move(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready] edited")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_move_to_ready_with_ungrilled_spec_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91 [status: new]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: ready]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("W-1", out)
        self.assertIn("not grilled", out)

    def test_move_to_ready_with_spec_staged_as_grilled_passes(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91 [status: new]")
        self.repo.write("TASKS_Done.md", GRILLED_HISTORY)
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: ready]")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_move_to_ready_reads_staged_spec_not_working_tree(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91 [status: new]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: ready]")
        self.repo.write("TASKS_Done.md", GRILLED_HISTORY)  # not staged
        self.assertNotEqual(self.repo.pre_commit()[0], 0)

    def test_move_to_ready_without_spec_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task [status: new]")
        self.stage_tasks("- [ ] W-1 Task [status: ready]")
        self.assertNotEqual(self.repo.pre_commit()[0], 0)

    def test_move_to_ready_with_override_passes(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91 [status: new]")
        self.stage_tasks('- [ ] W-1 Task — Spec: W-91 [status: ready] [override: Andreas 2026-12-01 "go"]')
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_no_marker_to_ready_with_ungrilled_spec_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: ready]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("not grilled", out)

    def test_legacy_ready_for_agent_to_ready_with_ungrilled_spec_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91 [ready-for-agent]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: ready]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("not grilled", out)

    def test_new_entry_straight_to_ready_with_ungrilled_spec_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.stage_tasks("- [ ] W-1 Task", "- [ ] W-2 New — Spec: W-91 [status: ready]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("W-2", out)

    def test_full_check_errors_in_staged_file_are_refused(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.stage_tasks("- [ ] W-1 Task", "- [ ] W-1 Again", "- [ ] W-3 Bad [status: sideways]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("duplicate ID W-1", out)
        self.assertIn("unknown status word", out)

    def test_long_line_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.stage_tasks("- [ ] W-1 Task " + "x" * 300)
        self.assertNotEqual(self.repo.pre_commit()[0], 0)

    def test_bad_override_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.stage_tasks("- [ ] W-1 Task [override: Andreas]")
        self.assertNotEqual(self.repo.pre_commit()[0], 0)

    def test_moving_done_entries_to_tasks_done_passes(self):
        self.repo.write("TASKS.md", tasks() + "- [x] W-1 Old — done 2026-11-01 — ok\n")
        self.repo.commit()
        self.repo.write("TASKS.md", tasks())
        self.repo.write("TASKS_Done.md", "# Done history\n\n- [x] W-1 Old — done 2026-11-01 — ok\n")
        self.repo.stage()
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_entry_left_in_both_files_is_refused(self):
        self.repo.write("TASKS.md", tasks() + "- [x] W-1 Old — done 2026-11-01 — ok\n")
        self.repo.commit()
        self.repo.write("TASKS_Done.md", "# Done history\n\n- [x] W-1 Old — done 2026-11-01 — ok\n")
        self.repo.stage()
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1)
        self.assertIn("duplicate ID W-1", out)

    def test_error_in_unstaged_working_tree_is_ignored(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.repo.write("TASKS.md", tasks("- [ ] W-1 Task", "- [ ] W-1 Dup"))  # not staged
        self.repo.write("notes.md", "x\n")
        self.repo.git("add", "notes.md")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_project_tasks_file_is_checked_and_compared(self):
        rel = "projects/p/TASKS.md"
        self.commit_tasks("- [ ] T-1 Task [status: merged abc1234 b 2026-11-30]", rel=rel)
        self.stage_tasks("- [ ] T-1 Task [status: new]", rel=rel)
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn(rel, out)

    def test_first_commit_without_head_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Repo(d)
            repo.write("TASKS.md", tasks("- [ ] W-1 A", "- [ ] W-1 B"))
            repo.stage()
            code, out = repo.pre_commit()
            self.assertNotEqual(code, 0)
            self.assertIn("duplicate ID", out)

    def test_works_from_a_linked_worktree(self):
        self.commit_tasks("- [ ] W-1 Task")
        wt = os.path.join(self._tmp.name + "-wt")
        self.repo.git("worktree", "add", "-q", "-b", "other", wt)
        try:
            wrepo = Repo.__new__(Repo)
            wrepo.root = wt
            wrepo.write("TASKS.md", tasks("- [ ] W-1 Task", "- [ ] W-1 Dup"))
            wrepo.stage()
            self.assertNotEqual(wrepo.pre_commit()[0], 0)
        finally:
            git(self._tmp.name, "worktree", "remove", "--force", wt, check=False)

    # --- review fixes ---

    def test_marker_removal_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-90")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("W-1", out)
        self.assertIn("removed", out)

    def test_marker_removal_with_override_passes(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        self.stage_tasks('- [ ] W-1 Task — Spec: W-90 [override: Andreas 2026-12-01 "reset"]')
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_deleting_a_whole_entry_is_allowed(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]", "- [ ] W-2 Other")
        self.stage_tasks("- [ ] W-2 Other")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_no_marker_straight_to_reviewed_is_gated(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: reviewed docs/R.md 2026-11-30]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("not grilled", out)

    def test_legacy_merged_to_merged_with_ungrilled_spec_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91 [merged]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: merged abc1234 b 2026-11-30]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("not grilled", out)

    def test_no_marker_to_ready_with_grilled_spec_passes(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91")
        self.repo.write("TASKS_Done.md", GRILLED_HISTORY)
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: ready]")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_malformed_marker_in_head_to_accepted_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-91 [status: sideways]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-91 [status: accepted Andreas 2026-11-30]")
        self.assertNotEqual(self.repo.pre_commit()[0], 0)

    def test_in_progress_spec_ticket_without_route_passes_silently(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.stage_tasks("- [ ] W-1 Task [status: new]")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_unknown_route_value_is_refused(self):
        self.commit_tasks("- [ ] W-1 Task")
        self.stage_tasks("- [ ] W-1 Task [status: new] [route: /grill]")
        code, out = self.repo.pre_commit()
        self.assertNotEqual(code, 0)
        self.assertIn("unknown route", out)

    def test_root_below_the_git_toplevel_is_checked(self):
        sub = os.path.join(self._tmp.name, "ws")
        write_config(sub)
        self.repo.write("ws/TASKS.md", tasks("- [ ] W-1 Task"))
        self.repo.commit()
        self.repo.write("ws/TASKS.md", tasks("- [ ] W-1 Task", "- [ ] W-1 Dup"))
        self.repo.stage()
        r = run_check(sub, "--pre-commit")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("duplicate ID W-1", r.stdout)

    # --- W-84: no skipped step, except ready -> reviewed (ticket without an integration branch) ---

    def test_ready_to_accepted_at_close_is_refused_as_a_skip(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        self.repo.write("TASKS.md", tasks() + "- [x] W-1 Task — Spec: W-90 "
                        "[status: accepted Andreas 91101c3 2026-12-09] — done 2026-12-09 — ok\n")
        self.repo.stage()
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1)
        self.assertIn("W-1", out)
        self.assertIn("skip", out)
        self.assertIn("reviewed", out)

    def test_ready_to_reviewed_passes_without_merged(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-90 [status: reviewed docs/R.md 91101c3 2026-12-14]")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_other_skips_are_refused_naming_the_missing_step(self):
        self.commit_tasks("- [ ] W-1 A — Spec: W-90 [status: merged abc1234 b 2026-12-14]",
                          "- [ ] W-2 B — Spec: W-90 [status: new]")
        self.stage_tasks("- [ ] W-1 A — Spec: W-90 [status: accepted Andreas 91101c3 2026-12-14]",
                         "- [ ] W-2 B — Spec: W-90 [status: merged abc1234 b 2026-12-14]")
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1)
        w1, w2 = (next(line for line in out.splitlines() if f"W-{n}:" in line) for n in (1, 2))
        self.assertIn("set 'reviewed'", w1)
        self.assertIn("set 'ready'", w2)

    def test_skip_with_override_passes(self):
        self.commit_tasks("- [ ] W-1 Task — Spec: W-90 [status: ready]")
        self.stage_tasks("- [ ] W-1 Task — Spec: W-90 [status: accepted Andreas 91101c3 2026-12-14] "
                         '[override: Andreas 2026-12-14 "skip it"]')
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_new_entry_may_start_at_merged_but_not_at_reviewed_or_accepted(self):
        self.commit_tasks("- [ ] W-9 Other")
        self.stage_tasks("- [ ] W-9 Other",
                         "- [ ] W-1 A — Spec: W-90 [status: merged abc1234 b 2026-12-14]",
                         "- [ ] W-2 B — Spec: W-90 [status: reviewed docs/R.md 91101c3 2026-12-14]",
                         "- [ ] W-3 C — Spec: W-90 [status: accepted Andreas 91101c3 2026-12-14]")
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1)
        self.assertNotIn("W-1:", out)
        w2, w3 = (next(line for line in out.splitlines() if f"W-{n}:" in line) for n in (2, 3))
        self.assertIn("skip", w2)
        self.assertIn("skip", w3)

    def test_skip_hints_name_review_doc_and_reachable_starts(self):
        self.commit_tasks("- [ ] W-1 A — Spec: W-90 [status: merged abc1234 b 2026-12-14]",
                          "- [ ] W-2 B — Spec: W-90 [merged]")
        self.stage_tasks("- [ ] W-1 A — Spec: W-90 [status: accepted Andreas 91101c3 2026-12-14]",
                         "- [ ] W-2 B — Spec: W-90 [status: reviewed docs/R.md 91101c3 2026-12-14]")
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1)
        w1, w2 = (next(line for line in out.splitlines() if f"W-{n}:" in line) for n in (1, 2))
        self.assertIn("set 'reviewed' (with review doc and commit) first", w1)
        self.assertIn("set 'ready' or 'merged' first", w2)


class TrackerFolderPreCommitTest(unittest.TestCase):
    """W-113: once a repository has a tracker folder (W-107), a commit on a working branch that adds a task file or a
    Done history is refused (scenario: a TASKS.md slips back after the migration); commits on `tracker` pass."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        os.makedirs(os.path.join(self._tmp.name, "ws"))
        self.repo = Repo(os.path.join(self._tmp.name, "ws"))
        self.repo.write("README.md", "x\n")
        self.repo.commit()
        self.tracker = Repo(add_tracker(self.repo.root, os.path.join(self._tmp.name, "ws-tracker")), init=False)
        write_config(self.tracker.root)

    def test_adding_a_task_file_on_a_working_branch_is_refused(self):
        for rel in ("TASKS.md", "projects/p/TASKS.md", "projects/p/TASKS_Done.md", "TASKS_Done.md"):
            with self.subTest(rel=rel):
                self.repo.write(rel, tasks("- [ ] W-1 Task"))
                self.repo.stage()
                try:
                    code, out = self.repo.pre_commit()
                finally:
                    self.repo.git("rm", "-q", "--cached", rel)
                    os.remove(os.path.join(self.repo.root, rel))
                self.assertEqual(code, 1, out)
                self.assertIn(rel, out)
                self.assertIn("tracker folder", out)
                self.assertIn("../ws-tracker", out)
                self.assertIn("task.py", out)
                self.assertIn(f"git restore --staged {rel}", out)

    def test_a_task_file_left_on_an_old_branch_may_not_change(self):
        """W-121 (scenario 4): a branch made before the migration still carries TASKS.md; an edit of it is refused
        like an added one, and removing it passes."""
        self.repo.write("TASKS.md", tasks("- [ ] W-1 Task"))
        self.repo.commit()
        self.repo.write("TASKS.md", tasks("- [ ] W-1 Task", "- [ ] W-2 Other"))
        self.repo.stage()
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1, out)
        self.assertIn("TASKS.md changed on a working branch", out)
        self.repo.git("rm", "-q", "-f", "TASKS.md")
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_other_files_on_a_working_branch_pass(self):
        self.repo.write("docs/TASKS-notes.md", "x\n")
        self.repo.stage()
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_adding_task_files_on_the_tracker_branch_passes(self):
        self.tracker.write("TASKS.md", tasks("- [ ] W-1 Task"))
        self.tracker.write("projects/p/TASKS_Done.md", "# Done\n")
        self.tracker.stage()
        self.assertEqual(self.tracker.pre_commit(), (0, ""))

    def test_the_patterns_come_from_the_tracker_config(self):  # Andreas 2026-12-14: review P3, option B
        write_config(self.repo.root, 'name = "ws"\ndeciders = ["Andreas"]\n\n[[tasks]]\npath = "TASKS.md"\n'
                                     'prefix = "W-"\n')   # the working branch's config lacks the project pattern
        self.repo.commit()
        self.repo.write("projects/q/TASKS.md", tasks("- [ ] T-1 Task"))
        self.repo.stage()
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1, out)
        self.assertIn("projects/q/TASKS.md added on a working branch", out)

    def test_a_working_branch_without_a_config_is_judged_by_the_tracker_config(self):  # after the migration
        self.repo.git("rm", "-q", "tracker.toml")
        self.repo.commit()
        self.repo.write("projects/q/TASKS_Done.md", "# Done\n")
        self.repo.stage()
        code, out = self.repo.pre_commit()
        self.assertEqual(code, 1, out)
        self.assertIn("projects/q/TASKS_Done.md added on a working branch", out)
        self.repo.git("rm", "-q", "--cached", "projects/q/TASKS_Done.md")
        os.remove(os.path.join(self.repo.root, "projects/q/TASKS_Done.md"))
        self.repo.write("README.md", "y\n")
        self.repo.stage()
        self.assertEqual(self.repo.pre_commit(), (0, ""))

    def test_an_invalid_tracker_config_is_reported_cleanly(self):  # review of f76e405
        write_file(self.tracker.root, "tracker.toml", "name = \n")
        self.repo.write("README.md", "y\n")
        self.repo.stage()
        for drop_own in (False, True):
            if drop_own:
                self.repo.git("rm", "-q", "--cached", "tracker.toml")
                os.remove(os.path.join(self.repo.root, "tracker.toml"))
            with self.subTest(own_config=not drop_own):
                code, out = self.repo.pre_commit()
                self.assertEqual(code, 2, out)
                self.assertIn("check-tasks:", out)
                self.assertNotIn("Traceback", out)

    def test_a_symlinked_root_shows_paths_from_the_root(self):  # review of f76e405
        link = os.path.join(self._tmp.name, "link")
        os.symlink(self.repo.root, link)
        self.repo.write("projects/q/TASKS.md", tasks("- [ ] T-1 Task"))
        self.repo.stage()
        r = run_check(link, "--pre-commit")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith("projects/q/TASKS.md:1:"), r.stdout)

    def test_without_a_tracker_folder_adding_a_task_file_passes(self):
        self.repo.git("worktree", "remove", "--force", self.tracker.root)
        self.repo.write("TASKS.md", tasks("- [ ] W-1 Task"))
        self.repo.stage()
        self.assertEqual(self.repo.pre_commit(), (0, ""))


if __name__ == "__main__":
    unittest.main()
