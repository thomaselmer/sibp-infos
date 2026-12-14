"""Tests for `task.py migrate` (W-115): one step moves a repository's ticket state onto the orphan branch `tracker`,
checked out in `<checkout>-tracker`, and removes it from the working branch.

The fixture is a copy of today's layout: the tracker tooling committed in `scripts/tracker/`, a root task file with its
Done history, a project task file, and specs with status lines. Each test runs the fixture's own `task.py`.

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import TRACKER, git, grilled_spec, grilling_record, write_config, write_file  # noqa: E402
from test_task import task_file  # noqa: E402

EVIDENCE = "grilled (docs/G.md, Andreas 2026-12-01)"
HISTORY = "# Done history — ws\n\nOlder Done entries, newest first.\n\n- [x] W-1 Old — done 2026-11-01 — fine\n"


class Layout(unittest.TestCase):
    """The repository `ws` on branch `main` in today's layout."""

    root_tasks = task_file(
        in_progress=["- [ ] W-5 The spec (`docs/S.md`) — started 2026-12-01"],
        open_=["- [ ] W-6 First [status: ready] (`docs/tickets/W-6.md`)",
               "- [ ] W-7 Second [status: new] (spec `docs/S.md`)\n  Blocked by: W-6",
               "- [ ] W-8 Plain task"],
        done=["- [x] W-4 Done one — done 2026-12-01 — ok"])
    app_tasks = task_file(open_=["- [ ] T-2 App task"])
    spec_status = f"Status: ticketed — {EVIDENCE}. Tickets W-6, W-7 in `docs/tickets/`."

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = os.path.realpath(self._tmp.name)
        self.root = os.path.join(self.base, "ws")
        self.folder = self.root + "-tracker"
        os.makedirs(self.root)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.name", "t")
        git(self.root, "config", "user.email", "t@example.invalid")
        write_config(self.root)
        shutil.copytree(TRACKER, os.path.join(self.root, "scripts", "tracker"),
                        ignore=shutil.ignore_patterns("tests", "__pycache__"))
        self.write("TASKS.md", self.root_tasks)
        self.write("TASKS_Done.md", HISTORY)
        self.write("projects/app/TASKS.md", self.app_tasks)
        self.write("docs/S.md", "# The spec\n\n" + grilled_spec(self.spec_status, "W-6", "G.md")
                   + "\nMore content.\n")
        self.write("docs/G.md", grilling_record("W-6"))
        self.write("docs/tickets/W-6.md", "# W-6\n\nSpec: `docs/S.md`.\n")
        self.write("README.md", "# ws\n")
        self.commit()

    def write(self, rel, text):
        write_file(self.root, rel, text)

    def commit(self, where=None):
        git(where or self.root, "add", "-A")
        git(where or self.root, "commit", "-q", "-m", "fixture")

    def migrate(self, *args, cwd=None):
        return subprocess.run([sys.executable, os.path.join(self.root, "scripts", "tracker", "task.py"), *args,
                               "migrate"], capture_output=True, text=True, cwd=cwd or self.root, timeout=60,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def on(self, branch, rel):
        r = git(self.root, "show", f"{branch}:{rel}", check=False)
        return r.stdout if r.returncode == 0 else None

    def files(self, branch):
        return set(git(self.root, "ls-tree", "-r", "--name-only", branch).stdout.split())


class Moves(Layout):
    def test_the_tracker_branch_takes_task_files_histories_config_and_tooling_and_main_drops_them(self):
        main_before = self.files("main")
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        tooling = {p for p in main_before if p.startswith("scripts/tracker/")}
        self.assertTrue(tooling)
        self.assertEqual(self.files("tracker"),
                         {"tracker.toml", "TASKS.md", "TASKS_Done.md", "projects/app/TASKS.md", ".gitignore"}
                         | tooling)
        self.assertEqual(self.on("tracker", "TASKS_Done.md"), HISTORY)
        self.assertEqual(self.on("tracker", "projects/app/TASKS.md"), self.app_tasks)
        self.assertEqual(self.files("main"),
                         main_before - tooling - {"TASKS.md", "TASKS_Done.md", "projects/app/TASKS.md"})
        self.assertEqual(git(self.root, "status", "--porcelain", "--untracked-files=all").stdout, "")

    def test_the_tracker_branch_shares_no_history_with_main_and_is_checked_out_beside_the_checkout(self):
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(self.root, "rev-list", "--count", "tracker").stdout.strip(), "1")
        self.assertNotEqual(git(self.root, "merge-base", "main", "tracker", check=False).returncode, 0)
        self.assertEqual(git(self.folder, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip(), "tracker")
        self.assertEqual(git(self.folder, "status", "--porcelain", "--untracked-files=all").stdout, "")
        self.assertIn(f"created the tracker folder {self.folder}", r.stdout)

    def test_it_says_to_reinstall_the_hooks_from_the_tracker_folder(self):
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"reinstall the hooks from the tracker folder: python3 "
                      f"{self.folder}/scripts/tracker/install.py {self.root}", r.stdout)

    def test_byte_code_the_hooks_leave_in_the_tracker_folder_is_no_hand_edit(self):
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        write_file(self.folder, "scripts/tracker/__pycache__/tasklib.cpython-312.pyc", "x")
        self.assertEqual(git(self.folder, "status", "--porcelain", "--untracked-files=all").stdout, "")


class Specs(Layout):
    def test_the_owner_gets_the_spec_marker_and_its_tickets_name_it(self):
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.on("tracker", "TASKS.md"), task_file(
            in_progress=["- [ ] W-5 The spec (`docs/S.md`) — started 2026-12-01\n"
                         f"  [spec: ticketed — {EVIDENCE}]"],
            open_=["- [ ] W-6 First [status: ready] (`docs/tickets/W-6.md`)\n  Spec: W-5",
                   "- [ ] W-7 Second [status: new] (spec `docs/S.md`)\n  Blocked by: W-6\n  Spec: W-5",
                   "- [ ] W-8 Plain task"],
            done=["- [x] W-4 Done one — done 2026-12-01 — ok"]))

    def test_the_spec_loses_its_status_clause_and_keeps_the_rest(self):
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        spec = self.on("main", "docs/S.md")
        self.assertNotIn("Status:", spec)
        self.assertIn("\n\nTickets W-6, W-7 in `docs/tickets/`.\n\n", spec)
        self.assertIn("More content.", spec)
        self.assertIn("edited the spec docs/S.md (status now in W-5)", r.stdout)

    def test_the_checker_passes_the_tracker_and_the_gate_reads_the_spec_entry(self):
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        check = subprocess.run([sys.executable, os.path.join(self.folder, "scripts", "tracker", "check_tasks.py"),
                                "--root", self.root], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertNotIn("spec", check.stdout + check.stderr)

    def test_a_grilled_spec_with_its_clause_in_mid_sentence_keeps_the_rest_capitalised(self):
        self.write("docs/S.md", "# The spec\n\n" + grilled_spec(
            f"Status: {EVIDENCE}; amended in place\nby a later grilling.", "W-6", "G.md"))
        self.commit()
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("\n\nAmended in place\nby a later grilling.\n\n", self.on("main", "docs/S.md"))
        self.assertIn(f"\n  [spec: {EVIDENCE}]\n", self.on("tracker", "TASKS.md"))

    def test_a_status_line_alone_is_dropped_with_its_paragraph(self):
        self.write("docs/S.md", f"# The spec\n\nStatus: ticketed — {EVIDENCE}.\n\nBody.\n")
        self.commit()
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.on("main", "docs/S.md"), "# The spec\n\nBody.\n")

    def test_an_owner_in_the_done_history_gets_the_marker_there(self):
        self.write("TASKS.md", self.root_tasks.replace(
            "- [ ] W-5 The spec (`docs/S.md`) — started 2026-12-01\n", ""))
        self.write("TASKS_Done.md", HISTORY + "- [x] W-3 The spec (`docs/S.md`) — done 2026-11-02 — specced\n")
        self.commit()
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [x] W-3 The spec (`docs/S.md`) — done 2026-11-02 — specced\n"
                      f"  [spec: ticketed — {EVIDENCE}]\n", self.on("tracker", "TASKS_Done.md"))
        self.assertIn("  Spec: W-3\n", self.on("tracker", "TASKS.md"))

    def test_project_tickets_name_their_project_spec_entry(self):
        self.write("projects/app/TASKS.md", task_file(open_=[
            "- [ ] T-1 App spec (`docs/A.md`)", "- [ ] T-3 App ticket [status: ready] (spec `docs/A.md`)"]))
        self.write("projects/app/docs/A.md", f"# A\n\nStatus: grilled (TASKS.md T-1, Andreas 2026-12-02)\n\nBody.\n")
        self.commit()
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.on("tracker", "projects/app/TASKS.md"), task_file(open_=[
            "- [ ] T-1 App spec (`docs/A.md`)\n  [spec: grilled (TASKS.md T-1, Andreas 2026-12-02)]",
            "- [ ] T-3 App ticket [status: ready] (spec `docs/A.md`)\n  Spec: T-1"]))
        self.assertEqual(self.on("main", "projects/app/docs/A.md"), "# A\n\nBody.\n")

    def test_done_tickets_of_a_moved_spec_name_its_entry_too_others_stay(self):
        self.write("TASKS.md", self.root_tasks.replace(
            "- [x] W-4 Done one — done 2026-12-01 — ok",
            "- [x] W-4 Done one [status: ready] (spec `docs/S.md`) — done 2026-12-01 — ok\n"
            "- [x] W-3 Other [status: ready] (spec `docs/Old.md`) — done 2026-11-01 — ok"))
        self.write("docs/Old.md", f"# Old\n\nStatus: {EVIDENCE}\n")
        self.commit()
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        tracker = self.on("tracker", "TASKS.md")
        self.assertIn("— done 2026-12-01 — ok\n  Spec: W-5\n- [x] W-3 Other", tracker)
        self.assertTrue(tracker.endswith("(spec `docs/Old.md`) — done 2026-11-01 — ok\n"))
        self.assertEqual(self.on("main", "docs/Old.md"), f"# Old\n\nStatus: {EVIDENCE}\n")

    def test_of_several_owning_entries_the_one_every_ticket_names_owns_the_spec(self):
        self.write("TASKS.md", self.root_tasks
                   .replace("- [ ] W-8 Plain task", "- [ ] W-8 Later slice, needs W-5 (`docs/S.md`)")
                   .replace("W-6 First [status: ready]", "W-6 First [status: ready] (W-5)")
                   .replace("W-7 Second [status: new]", "W-7 Second [status: new] (W-5)"))
        self.commit()
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        tracker = self.on("tracker", "TASKS.md")
        self.assertIn(f"W-5 The spec (`docs/S.md`) — started 2026-12-01\n  [spec: ticketed — {EVIDENCE}]\n", tracker)
        self.assertEqual(tracker.count("  Spec: W-5\n"), 2)
        self.assertIn("- [ ] W-8 Later slice, needs W-5 (`docs/S.md`)\n\n## Done", tracker)

    def test_a_spec_without_a_gate_status_stays_as_it_is(self):
        self.write("docs/S.md", "# The spec\n\nStatus: new, being written.\n")
        self.commit()
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.on("main", "docs/S.md"), "# The spec\n\nStatus: new, being written.\n")
        self.assertNotIn("Spec: W-5", self.on("tracker", "TASKS.md"))
        self.assertNotIn("[spec:", self.on("tracker", "TASKS.md"))


class Refuses(Layout):
    def assert_nothing_changed(self, reason):
        head = git(self.root, "rev-parse", "HEAD").stdout
        status = git(self.root, "status", "--porcelain").stdout
        r = self.migrate()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(reason, r.stderr)
        self.assertEqual(git(self.root, "branch", "--list", "tracker").stdout, "")
        self.assertFalse(os.path.exists(self.folder))
        self.assertEqual(git(self.root, "rev-parse", "HEAD").stdout, head)
        self.assertEqual(git(self.root, "status", "--porcelain").stdout, status)

    def test_a_spec_without_an_owning_entry(self):
        self.write("TASKS.md", self.root_tasks.replace("W-5 The spec (`docs/S.md`)", "W-5 The spec"))
        self.commit()
        self.assert_nothing_changed("spec docs/S.md (of W-6, W-7) has no owning entry in TASKS.md")

    def test_a_spec_with_two_owning_entries(self):
        self.write("TASKS.md", self.root_tasks.replace("- [ ] W-8 Plain task", "- [ ] W-8 Also (`docs/S.md`)"))
        self.commit()
        self.assert_nothing_changed("several owning entries: W-5, W-8")

    def test_several_owning_entries_none_named_by_id_by_every_ticket(self):
        self.write("TASKS.md", self.root_tasks
                   .replace("- [ ] W-8 Plain task", "- [ ] W-8 Also (`docs/S.md`)")
                   .replace("W-6 First [status: ready]", "W-6 First [status: ready] (W-50)")
                   .replace("W-7 Second [status: new]", "W-7 Second [status: new] (W-5)"))
        self.commit()
        self.assert_nothing_changed("several owning entries: W-5, W-8")

    def test_an_uncommitted_edit_of_a_task_file_or_spec(self):
        for rel in ("TASKS.md", "docs/S.md", "scripts/tracker/tasklib.py"):
            with self.subTest(rel=rel):
                with open(os.path.join(self.root, rel), "a", encoding="utf-8") as f:
                    f.write("\n")
                self.assert_nothing_changed(f"uncommitted edits in files the migration moves: {rel}")
                git(self.root, "checkout", "-q", "--", rel)

    def test_a_repository_with_a_tracker_branch(self):
        git(self.root, "branch", "tracker")
        r = self.migrate()
        self.assertEqual(r.returncode, 1)
        self.assertIn("already migrated", r.stderr)
        self.assertEqual(git(self.root, "rev-list", "--count", "main").stdout.strip(), "1")


    def test_a_working_branch_commit_the_pre_commit_hook_refuses(self):
        hook = write_file(self.root, ".git/hooks/pre-commit", "#!/bin/sh\necho no >&2\nexit 1\n")
        os.chmod(hook, 0o755)
        self.assert_nothing_changed("git could not commit the migration on the working branch")


class After(Layout):
    def tracker_task(self, *args, cwd):
        return subprocess.run([sys.executable, os.path.join(self.folder, "scripts", "tracker", "task.py"), *args],
                              capture_output=True, text=True, cwd=cwd, timeout=30,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def test_the_tracker_copy_of_task_py_writes_the_tracker_from_the_checkout_and_from_elsewhere(self):
        self.assertEqual(self.migrate().returncode, 0)
        for tid, cwd in (("W-8", self.root), ("W-7", self.base)):
            with self.subTest(cwd=cwd):
                r = self.tracker_task("line", tid, "Next: go on", cwd=cwd)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(f"  Next: go on\n", self.on("tracker", "TASKS.md"))
                self.assertFalse(os.path.exists(os.path.join(self.root, "TASKS.md")))
                self.assertEqual(git(self.folder, "status", "--porcelain").stdout, "")


class Pushes(Layout):
    def test_the_tracker_branch_is_pushed_to_origin_and_tracks_it(self):
        remote = os.path.join(self.base, "remote.git")
        git(self.base, "init", "-q", "--bare", remote)
        git(self.root, "remote", "add", "origin", remote)
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(remote, "rev-parse", "tracker").stdout, git(self.root, "rev-parse", "tracker").stdout)
        self.assertEqual(git(self.folder, "rev-parse", "--abbrev-ref", "tracker@{upstream}").stdout.strip(),
                         "origin/tracker")
        self.assertIn("pushed tracker to origin", r.stdout)

    def test_an_unreachable_origin_keeps_the_branch_local_with_a_note(self):
        git(self.root, "remote", "add", "origin", os.path.join(self.base, "missing.git"))
        r = self.migrate()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("note:", r.stdout)
        self.assertEqual(git(self.folder, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip(), "tracker")


if __name__ == "__main__":
    unittest.main()
