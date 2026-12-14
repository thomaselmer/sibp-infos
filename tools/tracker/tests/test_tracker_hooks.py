"""The installed hooks run the tracker folder's copy of the tooling (W-114, spec `docs/W-107_Tracker_Branch_Spec.md`,
"Tooling"): every hook command the install writes finds the repository's worktree on branch `tracker` first and runs
its guard and checker with `--root <session checkout>`; without a tracker folder, or without the tooling in it, the
hooks run the checkout's copy as before. The commands run through `sh` in the session's folder, as Claude Code does.
Run from the tracker folder: python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import (FOLDER, TRACKER, InstallFixture, add_tracker, claude_spawn, git, hookfiles,  # noqa: E402
                     tasks, write_config, write_file)
import tasklib  # noqa: E402

# A stand-in for a script of the tracker copy: it prints which copy ran and with which arguments.
STUB = 'import os, sys\nprint("RAN", os.path.realpath(__file__), *sys.argv[1:])\n'
R_CONFIG = ('install_mode = "offered"\nname = "own"\ndeciders = ["Thomas"]\n\n[[tasks]]\npath = "TASKS.md"\n'
            'prefix = "T-"\n')


class TrackerHooksFixture(InstallFixture):
    """The repository `repo` (installed), a worktree `wt` on branch `side` and, per test, a tracker folder
    `repo-tracker` on the orphan branch `tracker`."""

    def setUp(self):
        super().setUp()
        self.configure()
        write_file(self.root, "TASKS.md", tasks("- [ ] W-2 Ticket [status: new]"))
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.wt = os.path.join(os.path.dirname(self.root), "wt")
        git(self.root, "worktree", "add", "-q", "-b", "side", self.wt)
        self.tracker = os.path.join(os.path.dirname(self.root), "repo-tracker")

    def configure(self):
        """The repository's config (default: the workspace layout, committed install)."""

    def add_tracker(self, tooling="stub"):
        """The tracker folder; `tooling` "stub": its tracker folder holds stand-ins, "real": the tooling, None: none."""
        add_tracker(self.root, self.tracker)
        if tooling:
            for name in os.listdir(TRACKER):
                source = os.path.join(TRACKER, name)
                if name.endswith(".py"):
                    with open(source, encoding="utf-8") as f:
                        write_file(self.tracker, f"{FOLDER}/{name}", STUB if tooling == "stub" else f.read())
            write_config(self.tracker, self.read("tracker.toml"))

    def settings_command(self, event, script, settings=".claude/settings.json"):
        if settings.endswith(".toml"):
            import tomllib
            groups = tomllib.loads(self.read(settings))["hooks"][event]
        else:
            groups = json.loads(self.read(settings))["hooks"][event]
        return next(h["command"] for g in groups for h in g["hooks"] if script in h["command"])

    def run_sh(self, command, cwd, stdin="", project_dir=True):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        if project_dir:
            env["CLAUDE_PROJECT_DIR"] = cwd
        done = subprocess.run(["sh", "-c", command], cwd=cwd, input=stdin, env=env, capture_output=True, text=True,
                              timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done

    def ran(self, copy, script, *args):
        return f"RAN {os.path.join(copy, FOLDER, script)} {' '.join(args)}".rstrip()


class CommittedInstallTest(TrackerHooksFixture):

    def hooks(self, settings=".claude/settings.json", tool="claude"):
        return [("guard", self.settings_command("PreToolUse", "guard.py", settings), ("--tool", tool)),
                ("check_tasks", self.settings_command("SessionStart", "check_tasks.py", settings),
                 ("--group-specs", "--warnings"))]

    def test_hooks_run_the_tracker_copy_from_every_checkout(self):
        self.add_tracker()
        for settings, tool in ((".claude/settings.json", "claude"), (".codex/config.toml", "codex")):
            for name, command, args in self.hooks(settings, tool):
                for checkout in (self.root, self.wt, self.tracker):
                    with self.subTest(settings=settings, hook=name, checkout=checkout):
                        out = self.run_sh(command, checkout).stdout.strip()
                        self.assertEqual(out, self.ran(self.tracker, f"{name}.py", *args, "--root", checkout))

    def test_the_pre_commit_hook_runs_the_tracker_copy_on_the_committing_checkout(self):
        self.add_tracker()
        hook = self.path(".githooks/pre-commit")
        for checkout in (self.root, self.wt):
            with self.subTest(checkout=checkout):
                out = self.run_sh(f'sh "{hook}"', checkout).stdout.strip()
                self.assertEqual(out, self.ran(self.tracker, "check_tasks.py", "--pre-commit", "--root", checkout))

    def test_a_commit_in_the_tracker_folder_runs_the_tracker_check(self):
        """W-117 (W-115 run): a hook whose checker lies only on the working branches (ai-workspace's
        `scripts/pre_commit.py`) runs the tracker check its installer names on a commit made in the tracker folder;
        the path comes from the installer, not from where the copy writing the hook lies (paragraph_82b's copy lies
        at `tools/tracker`)."""
        self.add_tracker()
        hook = os.path.join(self._tmp.name, "pre-commit")
        done = subprocess.run([sys.executable, os.path.join(TRACKER, "hookfiles.py"), "pre-commit", hook,
                               "scripts/pre_commit.py", "# test hook", "test", f"{FOLDER}/check_tasks.py"],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        out = self.run_sh(f'sh "{hook}"', self.tracker).stdout.strip()
        self.assertEqual(out, self.ran(self.tracker, "check_tasks.py", "--pre-commit", "--root", self.tracker))

    def test_without_a_tracker_folder_the_hooks_run_the_checkouts_copy(self):
        for name, command, args in self.hooks():
            with self.subTest(hook=name):
                write_file(self.wt, f"{FOLDER}/{name}.py", STUB)
                out = self.run_sh(command, self.wt).stdout.strip()
                self.assertEqual(out, self.ran(self.wt, f"{name}.py", *args))

    def test_a_tracker_folder_without_the_tooling_runs_the_checkouts_copy(self):
        self.add_tracker(tooling=None)
        name, command, args = self.hooks()[0]
        write_file(self.wt, f"{FOLDER}/{name}.py", STUB)
        self.assertEqual(self.run_sh(command, self.wt).stdout.strip(), self.ran(self.wt, f"{name}.py", *args))

    def test_the_tracker_copy_judges_with_the_tracker_state_from_every_checkout(self):
        # W-2 is ready, and its spec entry W-3 grilled, only in the tracker (W-112, W-117)
        self.add_tracker(tooling="real")
        spec = "- [ ] W-3 The spec [spec: {}]"
        write_file(self.tracker, "TASKS.md", tasks("- [ ] W-2 Ticket [status: ready] — Spec: W-3",
                                                   spec.format("grilled (docs/S.md, Andreas 2026-12-01)")))
        command = self.hooks()[0][1]
        for checkout in (self.wt, self.root):
            with self.subTest(checkout=checkout):
                passed = self.run_sh(command, checkout, json.dumps(claude_spawn("Ticket: W-2", checkout)))
                self.assertEqual(passed.stdout, "", passed.stderr)
        write_file(self.tracker, "TASKS.md", tasks("- [ ] W-2 Ticket [status: ready] — Spec: W-3", spec.format("new")))
        refused = self.run_sh(command, self.root, json.dumps(claude_spawn("Ticket: W-2", self.root)))
        self.assertIn('"deny"', refused.stdout)
        self.assertIn("W-3 is not grilled", refused.stdout)


class OfferedInstallTest(TrackerHooksFixture):
    """The offered install names the repository by its absolute path; its hooks find the tracker folder the same way."""

    def configure(self):
        write_config(self.root, R_CONFIG)

    def test_hooks_run_the_tracker_copy(self):
        self.add_tracker()
        command = self.settings_command("PreToolUse", "guard.py", ".claude/settings.local.json")
        for checkout in (self.root, self.wt):
            with self.subTest(checkout=checkout):
                out = self.run_sh(command, checkout).stdout.strip()
                self.assertEqual(out, self.ran(self.tracker, "guard.py", "--tool", "claude", "--root", self.root))

    def test_the_pre_commit_hook_runs_the_tracker_copy(self):
        self.add_tracker()
        hook = os.path.join(self.root, ".git", "hooks", "pre-commit")
        out = self.run_sh(f'sh "{hook}"', self.wt).stdout.strip()
        self.assertEqual(out, self.ran(self.tracker, "check_tasks.py", "--pre-commit", "--root", self.wt))

    def test_after_the_migration_the_install_runs_from_the_tracker_folder(self):
        # the working branch holds no tooling any more: a fresh clone installs from its tracker folder (W-116)
        self.add_tracker(tooling="real")
        r = self.install(checkout=self.tracker)
        self.assertEqual(r.returncode, 0, r.stderr)
        write_file(self.tracker, f"{FOLDER}/guard.py", STUB)
        command = self.settings_command("PreToolUse", "guard.py", ".claude/settings.local.json")
        self.assertEqual(self.run_sh(command, self.wt).stdout.strip(),
                         self.ran(self.tracker, "guard.py", "--tool", "claude", "--root", self.root))

    def test_without_a_tracker_folder_the_hooks_run_the_checkouts_copy(self):
        command = self.settings_command("PreToolUse", "guard.py", ".claude/settings.local.json")
        write_file(self.root, f"{FOLDER}/guard.py", STUB)
        self.assertEqual(self.run_sh(command, self.wt).stdout.strip(),
                         self.ran(self.root, "guard.py", "--tool", "claude"))


class LookupTest(unittest.TestCase):
    """The sh lookup of the hook commands (hookfiles.tracker_lookup) finds the same tracker folder as
    tasklib.tracker_folder, from every checkout, without git."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = os.path.realpath(tmp.name)

    def repo(self, name):
        path = os.path.join(self.base, name)
        os.makedirs(path)
        git(path, "init", "-q", "-b", "main")
        write_file(path, "f", "x")
        git(path, "add", "f")
        git(path, "commit", "-q", "-m", "init")
        return path

    def assert_same(self, top, expected):
        self.assertEqual(tasklib.tracker_folder(top), expected)
        done = subprocess.run(["sh", "-c", hookfiles.tracker_lookup('"$1"') + 'printf %s "$t"', "sh", top],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual((done.stdout, done.stderr), (expected or "", ""))

    def test_from_every_checkout_of_a_repository_with_a_tracker_worktree(self):
        r = self.repo("r")
        wt, tracker = os.path.join(self.base, "wt"), os.path.join(self.base, "r-tracker")
        git(r, "worktree", "add", "-q", "-b", "side", wt)
        add_tracker(r, tracker)
        for top in (r, wt, tracker):
            with self.subTest(top=top):
                self.assert_same(top, tracker)

    def test_none_without_a_tracker_branch_checked_out(self):
        r = self.repo("r")
        git(r, "branch", "tracker")
        self.assert_same(r, None)

    def test_a_main_checkout_on_tracker(self):
        r = self.repo("r")
        git(r, "switch", "-q", "-c", "tracker")
        self.assert_same(r, r)

    def test_a_submodule_checked_out_on_tracker(self):
        other, r = self.repo("other"), self.repo("r")
        git(r, "-c", "protocol.file.allow=always", "submodule", "add", "-q", other, "sub")
        sub = os.path.join(r, "sub")
        git(sub, "switch", "-q", "-c", "tracker")
        self.assert_same(sub, sub)


if __name__ == "__main__":
    unittest.main()
