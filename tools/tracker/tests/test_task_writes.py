"""Tests for `task.py` writes in a tracker folder (W-110): lock, one commit per change, refusal on uncommitted
edits, creation of a missing tracker folder, and the commands that replace the edit tool.

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import add_tracker, git, grilled_spec, grilling_record, write_config, write_file  # noqa: E402
from test_task import TASK, TODAY, TaskRepo, task_file  # noqa: E402


class Tracker(TaskRepo):
    """A repository `ws` (branch `main`) with its tracker folder `ws-tracker` on branch `tracker`."""

    tracker_text = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01"])

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = os.path.realpath(self._tmp.name)
        self.root = os.path.join(self.base, "ws")
        os.makedirs(self.root)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.name", "t")
        git(self.root, "config", "user.email", "t@example.invalid")
        write_config(self.root)
        self.commit()
        self.tracker = add_tracker(self.root, os.path.join(self.base, "ws-tracker"))
        self.put("TASKS.md", self.tracker_text)
        self.commit_tracker()

    def put(self, rel, text):
        write_file(self.tracker, rel, text)

    def get(self, rel):
        with open(os.path.join(self.tracker, rel), encoding="utf-8") as f:
            return f.read()

    def commit_tracker(self):
        git(self.tracker, "add", "-A")
        git(self.tracker, "commit", "-q", "-m", "tracker")

    def commits(self):
        return int(git(self.tracker, "rev-list", "--count", "tracker").stdout)

    def committed(self, rel):
        return git(self.tracker, "show", f"tracker:{rel}").stdout

    def clean(self):
        return git(self.tracker, "status", "--porcelain", "--untracked-files=all").stdout == ""


class Commit(Tracker):
    def test_close_commits_its_change_at_once(self):
        before = self.commits()
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.commits(), before + 1)
        self.assertEqual(self.committed("TASKS.md"), task_file(done=[f"- [x] W-1 Build — done {TODAY} — built"]))
        self.assertTrue(self.clean())

    def test_the_pre_commit_hook_does_not_judge_task_py_commits(self):
        """W-117: task.py checks its own change and judges only what it brings in; the pre-commit check of the
        tracker folder judges the whole file, so a problem committed by hand would refuse every later change."""
        hook = os.path.join(self.root, ".git", "hooks", "pre-commit")
        write_file(self.root, ".git/hooks/pre-commit", "#!/bin/sh\necho refused >&2\nexit 1\n")
        os.chmod(hook, 0o755)
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.clean())


class Parallel(Tracker):
    tracker_text = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01",
                                          "- [ ] W-2 Test — started 2026-12-01"])

    def test_two_sessions_close_two_entries_at_once_and_both_land(self):
        """One session in the main checkout, the other in a worktree of its own."""
        side = os.path.join(self.base, "ws-side")
        git(self.root, "worktree", "add", "-q", "-b", "side", side)
        start = git(self.tracker, "rev-parse", "HEAD").stdout.strip()
        for round_ in range(3):
            with self.subTest(round=round_):
                git(self.tracker, "reset", "-q", "--hard", start)
                before = self.commits()
                runs = [subprocess.Popen([sys.executable, TASK, "--root", where, "close", tid, "done"],
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                        for where, tid in ((self.root, "W-1"), (side, "W-2"))]
                results = [(p.wait(timeout=60), p.stderr.read()) for p in runs]
                for p in runs:
                    p.stdout.close()
                    p.stderr.close()
                self.assertEqual([code for code, _ in results], [0, 0], results)
                self.assertEqual(self.commits(), before + 2)
                done = self.committed("TASKS.md")
                self.assertIn(f"- [x] W-1 Build — done {TODAY} — done", done)
                self.assertIn(f"- [x] W-2 Test — done {TODAY} — done", done)
                self.assertTrue(self.clean())


class Create(Tracker):
    def test_a_removed_tracker_folder_is_created_again_beside_the_main_checkout(self):
        git(self.root, "worktree", "remove", self.tracker)
        side = os.path.join(self.base, "ws-side")
        git(self.root, "worktree", "add", "-q", "-b", "side", side)
        r = subprocess.run([sys.executable, TASK, "--root", side, "close", "W-1", "built"], capture_output=True,
                           text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("created the tracker folder", r.stdout)
        self.assertEqual(self.committed("TASKS.md"), task_file(done=[f"- [x] W-1 Build — done {TODAY} — built"]))
        self.assertEqual(self.get("TASKS.md"), self.committed("TASKS.md"))

    def test_a_fresh_clone_gets_its_tracker_folder_from_the_remote_branch(self):
        clone = os.path.join(self.base, "clone")
        git(self.base, "clone", "-q", self.root, clone)
        git(clone, "config", "user.name", "t")
        git(clone, "config", "user.email", "t@example.invalid")
        r = subprocess.run([sys.executable, TASK, "--root", clone, "close", "W-1", "built"], capture_output=True,
                           text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        folder = os.path.join(self.base, "clone-tracker")
        self.assertEqual(git(folder, "branch", "--show-current").stdout.strip(), "tracker")
        self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", git(folder, "show", "HEAD:TASKS.md").stdout)

    def test_a_repository_without_a_tracker_branch_gets_no_folder(self):
        git(self.root, "worktree", "remove", self.tracker)
        git(self.root, "branch", "-q", "-D", "tracker")
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no branch tracker", r.stderr)
        self.assertFalse(os.path.exists(self.tracker))

    def test_a_folder_in_the_way_is_refused(self):
        git(self.root, "worktree", "remove", self.tracker)
        write_file(self.tracker, "mine.txt", "x\n")
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ws-tracker", r.stderr)
        self.assertIn("already exists", r.stderr)


class Status(Tracker):
    tracker_text = task_file(in_progress=["- [ ] W-1 Build [status: ready] [route: /implement] (`docs/t.md`) — started "
                                          "2026-12-01"],
                             open_=["- [ ] W-2 Plain thing (`docs/x.md`)"])

    def test_a_status_moves_forward_in_its_marker_and_is_committed(self):
        before = self.commits()
        r = self.run_task("status", "W-1", "reviewed", "docs/r.md", "abc1234", "2026-12-14")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [ ] W-1 Build [status: reviewed docs/r.md abc1234 2026-12-14] [route: /implement] "
                      "(`docs/t.md`) — started 2026-12-01\n", self.committed("TASKS.md"))
        self.assertEqual(self.commits(), before + 1)
        self.assertTrue(self.clean())

    def test_a_first_marker_goes_right_after_the_title(self):
        r = self.run_task("status", "W-2", "new")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [ ] W-2 Plain thing [status: new] (`docs/x.md`)\n", self.committed("TASKS.md"))

    def test_a_backward_move_is_refused_and_nothing_changes(self):
        before = self.commits()
        r = self.run_task("status", "W-1", "new")
        self.assertEqual(r.returncode, 1)
        self.assertIn("status moves backward from 'ready' to 'new'", r.stderr)
        self.assertEqual(self.commits(), before)
        self.assertEqual(self.get("TASKS.md"), self.tracker_text)

    def test_a_skip_and_bad_evidence_are_refused(self):
        r = self.run_task("status", "W-1", "accepted", "Andreas", "abc1234", "2026-12-14")
        self.assertEqual(r.returncode, 1)
        self.assertIn("status skips from 'ready' to 'accepted'", r.stderr)
        r = self.run_task("status", "W-1", "reviewed", "abc1234")
        self.assertEqual(r.returncode, 1)
        self.assertIn("wrong evidence for 'reviewed'", r.stderr)


class Claim(Tracker):
    tracker_text = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01"],
                             open_=["- [ ] W-2 Ticket [status: ready] (`docs/t.md`)\n  Blocked by: W-9\n  Note: kept",
                                    "- [ ] W-3 Plain task\n  Blocked by: W-1, W-9",
                                    "- [ ] W-4 Plain other"],
                             done=["- [x] W-9 Old — done 2026-12-01 — fine"])

    def test_a_spec_ticket_moves_to_in_progress_with_route_and_date_and_loses_its_done_blockers(self):
        r = self.run_task("claim", "W-2", "--route", "/implement")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.committed("TASKS.md"), task_file(
            in_progress=["- [ ] W-1 Build — started 2026-12-01",
                         f"- [ ] W-2 Ticket [status: ready] [route: /implement] (`docs/t.md`) — started {TODAY}\n"
                         "  Note: kept"],
            open_=["- [ ] W-3 Plain task\n  Blocked by: W-1, W-9", "- [ ] W-4 Plain other"],
            done=["- [x] W-9 Old — done 2026-12-01 — fine"]))

    def test_a_plain_task_keeps_its_open_blocker_listed_and_is_refused_while_it_is_open(self):
        r = self.run_task("claim", "W-3")
        self.assertEqual(r.returncode, 1)
        self.assertIn("W-3 is under In progress but Blocked by W-1", r.stderr)
        self.assertEqual(self.get("TASKS.md"), self.tracker_text)

    def test_a_plain_task_is_claimed_without_route(self):
        r = self.run_task("claim", "W-4")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"## In progress\n- [ ] W-1 Build — started 2026-12-01\n"
                      f"- [ ] W-4 Plain other — started {TODAY}\n", self.committed("TASKS.md"))

    def test_route_rules(self):
        for args, reason in ((("W-2",), "needs --route"), (("W-4", "--route", "/implement"), "plain task"),
                             (("W-2", "--route", "/build"), "unknown route"), (("W-1",), "already In progress"),
                             (("W-9",), "is done")):
            with self.subTest(args=args):
                r = self.run_task("claim", *args)
                self.assertEqual(r.returncode, 1)
                self.assertIn(reason, r.stderr)


class Lines(Tracker):
    tracker_text = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01\n  Next: old step\n  Note: kept",
                                          "- [ ] W-2 Other — started 2026-12-01"])

    def test_a_line_goes_to_the_end_of_the_entry(self):
        r = self.run_task("line", "W-2", 'Decided (Andreas 2026-12-14: "yes")')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('- [ ] W-2 Other — started 2026-12-01\n  Decided (Andreas 2026-12-14: "yes")\n',
                      self.committed("TASKS.md"))

    def test_a_next_line_replaces_the_old_one(self):
        r = self.run_task("line", "W-1", "Next: new step")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [ ] W-1 Build — started 2026-12-01\n  Note: kept\n  Next: new step\n- [ ] W-2",
                      self.committed("TASKS.md"))

    def test_a_long_or_multi_line_text_is_refused(self):
        for text, reason in (("x" * 300, "limit 300"), ("a\nb", "one non-empty line"), (" ", "one non-empty line")):
            with self.subTest(reason=reason):
                r = self.run_task("line", "W-2", text)
                self.assertEqual(r.returncode, 1)
                self.assertIn(reason, r.stderr)


class Blocking(Tracker):
    tracker_text = task_file(open_=["- [ ] W-1 One", "- [ ] W-2 Two\n  Blocked by: W-1", "- [ ] W-3 Three\n  Note: x"],
                             done=["- [x] W-9 Old — done 2026-12-01 — fine"])

    def test_block_adds_to_the_list_or_starts_one(self):
        r = self.run_task("block", "W-3", "W-1", "W-2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [ ] W-3 Three\n  Note: x\n  Blocked by: W-1, W-2\n", self.committed("TASKS.md"))
        r = self.run_task("block", "W-2", "W-3", "W-1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("W-2 is already blocked by W-1", r.stderr)

    def test_block_by_a_done_missing_or_the_entry_itself_is_refused(self):
        for blocker, reason in (("W-9", "which is done"), ("W-7", "does not exist"), ("W-3", "itself")):
            with self.subTest(blocker=blocker):
                r = self.run_task("block", "W-3", blocker)
                self.assertEqual(r.returncode, 1)
                self.assertIn(reason, r.stderr)

    def test_unblock_drops_an_item_and_an_emptied_line(self):
        r = self.run_task("unblock", "W-2", "W-1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [ ] W-2 Two\n- [ ] W-3", self.committed("TASKS.md"))
        r = self.run_task("unblock", "W-3", "W-1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("W-3 is not blocked by W-1", r.stderr)


class AddAndMove(Tracker):
    tracker_text = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01"], open_=["- [ ] W-2 Two"],
                             done=["- [x] W-4 Old — done 2026-12-01 — fine"])

    def setUp(self):
        super().setUp()
        self.put("TASKS_Done.md", "# Done history\n\n- [x] W-5 Older — done 2026-11-01 — fine\n")
        self.commit_tracker()

    def test_add_takes_the_next_id_after_the_file_and_its_history(self):
        r = self.run_task("add", "W-", "New thing (`docs/n.md`)", "--line", "Why: because")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("added W-6", r.stdout)
        self.assertIn("## Open\n- [ ] W-2 Two\n- [ ] W-6 New thing (`docs/n.md`)\n  Why: because\n",
                      self.committed("TASKS.md"))

    def test_add_into_another_section_and_a_project_file(self):
        write_file(self.tracker, "projects/p/TASKS.md", task_file(open_=["- [ ] T-3 Three"]))
        self.commit_tracker()
        r = self.run_task("--project", "p", "add", "T-", "Ask Andreas", "--section", "Blocked")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("## Blocked\n- [ ] T-4 Ask Andreas\n", self.committed("projects/p/TASKS.md"))
        r = self.run_task("add", "T-", "Which project?")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--project", r.stderr)
        r = self.run_task("add", "X-", "Unknown")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no task file", r.stderr)

    def test_add_never_starts_in_progress_or_done(self):
        for section, way in (("In progress", "task.py claim"), ("Done", "task.py close")):
            with self.subTest(section=section):
                r = self.run_task("add", "W-", "New", "--section", section)
                self.assertEqual(r.returncode, 1)
                self.assertIn(way, r.stderr)

    def test_move_to_blocked_and_back(self):
        r = self.run_task("move", "W-1", "Blocked")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("## Blocked\n- [ ] W-1 Build — started 2026-12-01\n", self.committed("TASKS.md"))
        r = self.run_task("move", "W-1", "In progress")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.committed("TASKS.md"), self.tracker_text)

    def test_move_refusals(self):
        for args, reason in ((("W-2", "In progress"), "claim"), (("W-2", "Done"), "close"),
                             (("W-2", "Later"), "no section"), (("W-4", "Open"), "is done")):
            with self.subTest(args=args):
                r = self.run_task("move", *args)
                self.assertEqual(r.returncode, 1)
                self.assertIn(reason, r.stderr)


class HandEdits(Tracker):
    def test_an_uncommitted_edit_is_refused_and_named_with_its_lines(self):
        edited = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01\n  Next: by hand\n  Note: also"])
        self.put("TASKS.md", edited)
        before = self.commits()
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 1)
        self.assertIn("uncommitted", r.stderr)
        self.assertIn("TASKS.md (lines 7-8)", r.stderr)
        self.assertEqual(self.get("TASKS.md"), edited)
        self.assertEqual(self.commits(), before)

    def test_a_staged_edit_and_a_new_file_are_named_too(self):
        self.put("TASKS.md", self.tracker_text.replace("Build", "Build it"))
        git(self.tracker, "add", "TASKS.md")
        self.put("notes.md", "mine\n")
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 1)
        self.assertIn("TASKS.md (line 6)", r.stderr)
        self.assertIn("notes.md (new file)", r.stderr)


class SpecEntries(Tracker):
    """W-112: `task.py spec` sets a spec entry's `[spec: …]` marker; grilled, specced and ticketed run the
    grilling-record check on the spec (`--doc`) and its records in the worktree task.py is run from."""

    tracker_text = task_file(in_progress=["- [ ] W-1 The spec (`docs/S.md`) — started 2026-12-01"],
                             open_=["- [ ] W-2 Ticket [status: new]\n  Spec: W-1"])
    EVIDENCE = "(docs/G.md, Andreas 2026-12-14)"

    def write_spec(self, record):
        """A spec with no status line (the tracker holds it) and its grilling record, in the main checkout."""
        write_file(self.root, "docs/S.md", grilled_spec("W-2", "G.md"))
        write_file(self.root, "docs/G.md", record)

    def test_grilled_is_committed_when_the_records_hold(self):
        self.write_spec(grilling_record("W-2"))
        before = self.commits()
        r = self.run_task("spec", "W-1", "grilled", self.EVIDENCE, "--doc", "docs/S.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"- [ ] W-1 The spec [spec: grilled {self.EVIDENCE}] (`docs/S.md`) — started 2026-12-01\n",
                      self.committed("TASKS.md"))
        self.assertEqual(self.commits(), before + 1)
        self.assertTrue(self.clean())

    def test_grilled_is_refused_when_the_records_do_not_hold(self):
        self.write_spec(grilling_record("W-7"))       # traced to a task that does not exist
        before = self.commits()
        r = self.run_task("spec", "W-1", "grilled", self.EVIDENCE, "--doc", "docs/S.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("W-7", r.stderr)
        self.assertIn("docs/G.md", r.stderr)
        self.assertEqual(self.commits(), before)
        self.assertEqual(self.get("TASKS.md"), self.tracker_text)

    def test_the_check_runs_in_the_worktree_task_py_is_run_from(self):
        side = os.path.join(self.base, "ws-side")
        git(self.root, "worktree", "add", "-q", "-b", "side", side)
        self.write_spec(grilling_record("W-7"))       # the main checkout's records do not hold
        write_file(side, "docs/S.md", grilled_spec("W-2", "G.md"))
        write_file(side, "docs/G.md", grilling_record("W-2"))
        r = subprocess.run([sys.executable, TASK, "--root", side, "spec", "W-1", "ticketed", "—", "grilled",
                            self.EVIDENCE, "--doc", "docs/S.md"], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"[spec: ticketed — grilled {self.EVIDENCE}]", self.committed("TASKS.md"))

    def test_run_from_a_worktree_without_root_it_checks_that_worktree(self):
        """W-121 (W-107 review): as documented, `task.py` is run from a checkout without --root, and the working
        branches hold no tracker.toml (it lies only in the tracker folder); the spec is still read in the checkout
        task.py is run from, not in the main checkout."""
        write_config(self.tracker)
        self.commit_tracker()
        git(self.root, "rm", "-q", "tracker.toml")
        git(self.root, "commit", "-q", "-m", "config lies on tracker")
        side = os.path.join(self.base, "ws-side")
        git(self.root, "worktree", "add", "-q", "-b", "side", side)
        self.write_spec(grilling_record("W-7"))       # the main checkout's records do not hold
        write_file(side, "docs/S.md", grilled_spec("W-2", "G.md"))
        write_file(side, "docs/G.md", grilling_record("W-2"))
        r = subprocess.run([sys.executable, TASK, "spec", "W-1", "ticketed", "—", "grilled", self.EVIDENCE,
                            "--doc", "docs/S.md"], capture_output=True, text=True, timeout=30, cwd=side)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"[spec: ticketed — grilled {self.EVIDENCE}]", self.committed("TASKS.md"))

    def test_a_gate_word_needs_its_spec_document_and_evidence(self):
        self.write_spec(grilling_record("W-2"))
        r = self.run_task("spec", "W-1", "grilled", self.EVIDENCE)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--doc", r.stderr)
        r = self.run_task("spec", "W-1", "grilled", self.EVIDENCE, "--doc", "docs/Missing.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("docs/Missing.md", r.stderr)
        r = self.run_task("spec", "W-1", "grilled", "--doc", "docs/S.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("wrong evidence for spec 'grilled'", r.stderr)
        self.assertEqual(self.get("TASKS.md"), self.tracker_text)

    def test_a_spec_document_the_entry_does_not_show_is_refused(self):
        self.write_spec(grilling_record("W-2"))
        write_file(self.root, "docs/Other.md", grilled_spec("W-2", "G.md"))   # its records hold too
        r = self.run_task("spec", "W-1", "grilled", self.EVIDENCE, "--doc", "docs/Other.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("docs/Other.md", r.stderr)
        self.assertIn("docs/S.md", r.stderr)
        self.assertEqual(self.get("TASKS.md"), self.tracker_text)

    def test_new_needs_no_document_and_a_ready_ticket_then_waits_for_grilled(self):
        r = self.run_task("spec", "W-1", "new")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [ ] W-1 The spec [spec: new] (`docs/S.md`)", self.committed("TASKS.md"))
        r = self.run_task("status", "W-2", "ready")
        self.assertEqual(r.returncode, 1)
        self.assertIn("spec entry W-1 is not grilled", r.stderr)
        self.write_spec(grilling_record("W-2"))
        self.assertEqual(self.run_task("spec", "W-1", "grilled", self.EVIDENCE, "--doc", "docs/S.md").returncode, 0)
        r = self.run_task("status", "W-2", "ready")
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
