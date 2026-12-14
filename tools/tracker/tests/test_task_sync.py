"""Tests for `task.py` syncing the tracker branch with its remote after each change (W-111): fetch, rebase and push
when the remote is reachable; offline the commit stays and goes with the next change; a rebase conflict leaves the
tracker folder clean.

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import git, write_file  # noqa: E402
from test_task import TASK, TODAY, task_file  # noqa: E402
from test_task_writes import Tracker  # noqa: E402


class Synced(Tracker):
    """The repository `ws` with a local bare remote `remote.git` (origin) that holds `main` and `tracker`."""

    tracker_text = task_file(in_progress=["- [ ] W-1 Build — started 2026-12-01",
                                          "- [ ] W-2 Test — started 2026-12-01"])

    def setUp(self):
        super().setUp()
        self.remote = os.path.join(self.base, "remote.git")
        git(self.base, "init", "-q", "--bare", "-b", "main", self.remote)
        git(self.root, "remote", "add", "origin", self.remote)
        git(self.root, "push", "-q", "origin", "main")
        git(self.tracker, "push", "-q", "-u", "origin", "tracker")

    def on_remote(self, rel="TASKS.md"):
        return git(self.remote, "show", f"tracker:{rel}").stdout

    def task_in(self, where, *args):
        return subprocess.run([sys.executable, TASK, "--root", where, *args], capture_output=True, text=True,
                              timeout=60)

    def second_clone(self):
        """A second clone `other` of the remote with its own tracker folder `other-tracker`."""
        other = os.path.join(self.base, "other")
        git(self.base, "clone", "-q", self.remote, other)
        git(other, "config", "user.name", "t")
        git(other, "config", "user.email", "t@example.invalid")
        git(other, "worktree", "add", "-q", "--track", "-b", "tracker", other + "-tracker", "origin/tracker")
        return other


class Push(Synced):
    def test_a_change_is_pushed(self):
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", self.on_remote())
        self.assertEqual(git(self.remote, "rev-parse", "tracker").stdout,
                         git(self.tracker, "rev-parse", "HEAD").stdout)

    def test_a_second_clones_change_is_rebased_in_before_the_push(self):
        other = self.second_clone()
        r = self.task_in(other, "close", "W-2", "tested")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        remote = self.on_remote()
        self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", remote)
        self.assertIn(f"- [x] W-2 Test — done {TODAY} — tested", remote)
        self.assertEqual(self.get("TASKS.md"), remote)
        parents = git(self.remote, "log", "--format=%P", "tracker").stdout.splitlines()
        self.assertTrue(all(len(p.split()) <= 1 for p in parents), "no merge commits on tracker")
        self.assertTrue(self.clean())

    def test_the_second_clone_reads_the_change_with_its_next_command(self):
        other = self.second_clone()
        self.assertEqual(self.run_task("close", "W-1", "built").returncode, 0)
        r = self.task_in(other, "line", "W-2", "Next: more tests.")
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(other + "-tracker", "TASKS.md"), encoding="utf-8") as f:
            self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", f.read())


class Offline(Synced):
    def test_offline_the_change_is_committed_and_the_next_change_pushes_both(self):
        away = self.remote + ".away"
        os.rename(self.remote, away)
        before = self.commits()
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not reachable", r.stdout)
        self.assertIn("goes with the next change", r.stdout)
        self.assertEqual(self.commits(), before + 1)
        self.assertTrue(self.clean())
        os.rename(away, self.remote)
        r = self.run_task("close", "W-2", "tested")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("note:", r.stdout)
        remote = self.on_remote()
        self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", remote)
        self.assertIn(f"- [x] W-2 Test — done {TODAY} — tested", remote)

    def test_a_refused_command_offline_changes_nothing(self):
        os.rename(self.remote, self.remote + ".away")
        before = self.commits()
        r = self.run_task("close", "W-9", "nothing")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.commits(), before)


class Conflict(Synced):
    def test_a_rebase_conflict_leaves_the_folder_clean_and_says_what_to_do(self):
        other = self.second_clone()
        away = self.remote + ".away"
        os.rename(self.remote, away)
        self.assertEqual(self.run_task("line", "W-1", "Next: build here.").returncode, 0)
        os.rename(away, self.remote)
        r = self.task_in(other, "line", "W-1", "Next: build there.")
        self.assertEqual(r.returncode, 0, r.stderr)
        head = git(self.tracker, "rev-parse", "HEAD").stdout
        r = self.run_task("line", "W-2", "Next: test.")
        self.assertEqual(r.returncode, 1)
        self.assertIn("change the same lines", r.stderr)
        self.assertIn("rebase --continue", r.stderr)
        self.assertIn("run task.py again", r.stderr)
        self.assertEqual(git(self.tracker, "rev-parse", "HEAD").stdout, head)
        self.assertTrue(self.clean())
        rebase_state = git(self.tracker, "rev-parse", "--path-format=absolute", "--git-path", "rebase-merge").stdout
        self.assertFalse(os.path.exists(rebase_state.strip()))
        self.assertNotIn("Next: test.", self.get("TASKS.md"))


class Race(Synced):
    """A second clone pushes between this task.py's fetch and its push (a pre-push hook of `ws` pushes the second
    clone's waiting commit once)."""

    def race(self, rel, text):
        other = self.second_clone()
        folder = other + "-tracker"
        write_file(folder, rel, text)
        git(folder, "commit", "-q", "-am", "other")
        hook = write_file(self.root, ".git/hooks/pre-push",
                          "#!/bin/sh\nfor v in $(env | sed -n 's/^\\(GIT_[A-Z_]*\\)=.*/\\1/p'); do unset $v; done\n"
                          f"if [ ! -e '{self.base}/raced' ]; then touch '{self.base}/raced'; "
                          f"git -C '{folder}' push -q; fi\n")
        os.chmod(hook, 0o755)

    def test_a_push_rejected_because_the_remote_moved_on_is_rebased_and_pushed_again(self):
        self.race("TASKS.md", self.tracker_text.replace("# Tasks", "# Tasks of ws"))
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("note:", r.stdout)
        remote = self.on_remote()
        self.assertIn("# Tasks of ws", remote)
        self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", remote)
        self.assertTrue(self.clean())

    def test_a_conflict_after_the_commit_keeps_the_change_and_says_what_to_do(self):
        self.race("TASKS.md", self.tracker_text.replace("W-1 Build", "W-1 Build it"))
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("committed", r.stdout)
        self.assertIn("rebase --continue", r.stdout)
        self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", self.committed("TASKS.md"))
        self.assertTrue(self.clean())
        self.assertNotIn("W-1 Build — done", self.on_remote())


class FirstPush(Synced):
    def test_a_tracker_branch_without_upstream_is_pushed_to_origin_and_tracks_it(self):
        git(self.tracker, "branch", "--unset-upstream")
        git(self.remote, "branch", "-D", "tracker")
        r = self.run_task("close", "W-1", "built")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"- [x] W-1 Build — done {TODAY} — built", self.on_remote())
        self.assertEqual(git(self.tracker, "rev-parse", "--abbrev-ref", "tracker@{upstream}").stdout.strip(),
                         "origin/tracker")


if __name__ == "__main__":
    unittest.main()
