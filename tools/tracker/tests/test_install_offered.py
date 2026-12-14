"""Tests for the offered install mode of `install.py` (`install_mode = "offered"` in `tracker.toml`).

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import (FOLDER, WORKSPACE_CONFIG, InstallFixture, claude_spawn, codex_spawn, git, hookfiles,  # noqa: E402
                     run_guard, tasks, write_config, write_file)


class OfferedInstallTest(InstallFixture):
    """The shared repository fixture, with the mode set to offered and one commit."""

    def setUp(self):
        super().setUp()
        write_config(self.root, 'install_mode = "offered"\n' + WORKSPACE_CONFIG)
        write_file(self.root, "TASKS.md", "# Tasks\n\n## In progress\n\n## Blocked\n\n## Open\n\n## Done\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")

    def status(self, root=None):
        return git(root or self.root, "status", "--porcelain").stdout

    def test_writes_only_personal_and_ignored_files(self):
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("guard.py", self.read(".claude/settings.local.json"))
        self.assertIn("check_tasks.py", self.read(".claude/settings.local.json"))
        self.assertIn("guard.py", self.read(".codex/config.toml"))
        self.assertTrue(os.access(self.common_hook(), os.X_OK))
        self.assertEqual(self.exclude_lines(), [".claude/settings.local.json", ".codex/config.toml"])
        self.assertFalse(os.path.exists(self.path(".gitignore")))
        self.assertFalse(os.path.exists(self.path(".claude/settings.json")))
        self.assertFalse(os.path.exists(self.path(".githooks")))
        self.assertEqual(git(self.root, "config", "--local", "core.hooksPath", check=False).stdout.strip(), "")
        self.assertEqual(self.status(), "")

    def test_an_install_in_a_worktree_leaves_every_worktree_clean(self):
        wt = os.path.join(os.path.dirname(self.root), "wt")  # beside the main checkout, not untracked inside it
        git(self.root, "worktree", "add", "-q", "-b", "side", wt)
        r = self.install(wt, checkout=wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(wt, ".claude/settings.local.json")))
        self.assertEqual(self.exclude_lines(), [".claude/settings.local.json", ".codex/config.toml"])
        self.assertEqual(self.status(wt), "")
        self.assertEqual(self.install().returncode, 0)  # the main checkout: nothing more to exclude
        self.assertEqual(self.exclude_lines(), [".claude/settings.local.json", ".codex/config.toml"])
        self.assertEqual((self.status(), self.status(wt)), ("", ""))

    def test_the_global_guard_steps_aside_in_the_installed_checkout_and_judges_a_fresh_worktree(self):
        write_file(self.root, "projects/p/TASKS.md", tasks("- [ ] T-1 Ticket [status: new]"))
        git(self.root, "add", "projects")
        git(self.root, "commit", "-q", "-m", "tasks")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        wt = os.path.join(self.root, ".wt")
        git(self.root, "worktree", "add", "-q", "-b", "side", wt)
        with tempfile.TemporaryDirectory() as other:  # the global guard's own repository, elsewhere
            write_config(other)

            def global_guard(event, start):
                return run_guard(other, event, start)

            spawn = lambda cwd: claude_spawn("Ticket: p T-1", cwd)  # noqa: E731
            self.assertEqual(global_guard(spawn(self.root), self.root), "")
            self.assertIn("T-1", global_guard(spawn(wt), wt))
            self.assertIn("T-1", global_guard(codex_spawn({"message": "Ticket: p T-1"}, self.root), None))

    def test_an_entry_of_an_install_before_absolute_paths_is_replaced_not_duplicated(self):
        old = f'python3 "$(git rev-parse --show-toplevel)/{FOLDER}/guard.py" --tool claude'
        write_file(self.root, ".claude/settings.local.json", json.dumps({"hooks": {"PreToolUse": [
            {"matcher": "Agent|Workflow|Bash", "hooks": [{"type": "command", "command": old}]}]}}))
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        groups = json.loads(self.read(".claude/settings.local.json"))["hooks"]["PreToolUse"]
        commands = [h["command"] for g in groups for h in g["hooks"]]
        self.assertEqual(commands, [f'[ -f "{self.root}/{FOLDER}/guard.py" ] && exec python3 '
                                    f'"{self.root}/{FOLDER}/guard.py" --tool claude; echo "tracker hook: '
                                    f'{self.root}/{FOLDER}/guard.py not found; the command is not guarded" >&2'])

    def test_the_offered_guard_entry_counts_as_installed_and_a_foreign_guard_does_not(self):
        self.assertEqual(self.install().returncode, 0)
        self.assertTrue(hookfiles.guard_installed(self.root))
        foreign = os.path.join(os.path.dirname(self.root), "foreign")
        command = 'python3 "/opt/x/guard.py" --tool claude'
        write_file(foreign, ".claude/settings.local.json", json.dumps({"hooks": {"PreToolUse": [
            {"matcher": "Bash", "hooks": [{"type": "command", "command": command}]}]}}))
        self.assertFalse(hookfiles.guard_installed(foreign))

    def test_a_repository_path_that_would_break_the_absolute_command_is_refused(self):
        odd = os.path.join(os.path.dirname(self.root), "a$b")
        os.rename(self.root, odd)
        self.root = odd
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("$", r.stderr)
        self.assertFalse(os.path.exists(self.path(".claude/settings.local.json")))

    def test_a_commit_in_a_new_worktree_runs_the_check(self):
        self.install()
        wt = os.path.join(self.root, ".wt")
        git(self.root, "worktree", "add", "-q", "-b", "side", wt)
        write_file(wt, "TASKS.md", "# Tasks\n\n## In progress\n\n## Blocked\n\n## Open\n"
                   "- [ ] T-1 Task [status: bogus]\n\n## Done\n")
        git(wt, "add", "TASKS.md")
        bad = git(wt, "commit", "-q", "-m", "bad", check=False)
        self.assertNotEqual(bad.returncode, 0, bad.stdout + bad.stderr)
        self.assertIn("T-1", bad.stdout + bad.stderr)

    def test_second_run_changes_nothing_and_prints_the_codex_step(self):
        self.install()
        hook = self.common_hook()
        files = (".claude/settings.local.json", ".codex/config.toml", ".git/info/exclude")
        before = [self.read(f) for f in files]
        with open(hook, encoding="utf-8") as f:
            hook_before = f.read()
        r = self.install()
        self.assertEqual(before, [self.read(f) for f in files])
        with open(hook, encoding="utf-8") as f:
            self.assertEqual(f.read(), hook_before)
        self.assertIn("/hooks", r.stdout)
        for line in (".claude/settings.local.json: guard same", ".codex/config.toml: session-start check same",
                     ".git/hooks/pre-commit: same", ".git/info/exclude: same"):
            self.assertIn(line, r.stdout.splitlines())
        self.assertNotIn("added", r.stdout)

    def common(self, *rel):
        common = git(self.root, "rev-parse", "--git-common-dir").stdout.strip()
        return os.path.join(self.root, common, *rel)

    def common_hook(self):
        return self.common("hooks", "pre-commit")

    def exclude_lines(self):
        """The lines of the clone's `info/exclude` that are no comments."""
        with open(self.common("info", "exclude"), encoding="utf-8") as f:
            return [line for line in f.read().splitlines() if line and not line.startswith("#")]

    def test_a_name_git_already_ignores_gets_no_line_and_gitignore_is_left_alone(self):
        write_file(self.root, ".gitignore", "build/\n.codex/config.toml\n")
        self.install()
        self.install()
        self.assertEqual(self.read(".gitignore"), "build/\n.codex/config.toml\n")
        self.assertEqual(self.exclude_lines(), [".claude/settings.local.json"])

    def test_existing_exclude_lines_are_kept_and_not_duplicated(self):
        write_file(self.common("info"), "exclude", "# git's comment\nbuild/\n.codex/config.toml")
        self.install()
        self.install()
        self.assertEqual(self.exclude_lines(), ["build/", ".codex/config.toml", ".claude/settings.local.json"])

    def test_a_broader_existing_pattern_needs_no_new_line(self):
        write_file(self.root, ".gitignore", ".claude/\n")
        r = self.install()
        self.assertEqual(self.exclude_lines(), [".codex/config.toml"])
        self.assertIn(".git/info/exclude: added .codex/config.toml", r.stdout)

    def test_a_written_file_that_git_tracks_is_named(self):
        write_file(self.root, ".codex/config.toml", "# mine\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "codex config")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(".codex/config.toml: tracked by git, so ignoring it has no effect; "
                      "run 'git rm --cached .codex/config.toml' to stop tracking it", r.stdout)
        self.assertNotIn(".claude/settings.local.json: tracked", r.stdout)

    def test_a_foreign_pre_commit_hook_is_left_alone_with_a_message(self):
        hook = self.common_hook()
        write_file(os.path.dirname(hook), "pre-commit", "#!/bin/sh\necho mine\n")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(hook, encoding="utf-8") as f:
            self.assertEqual(f.read(), "#!/bin/sh\necho mine\n")
        self.assertIn("left alone", r.stdout)

    def test_a_hooks_path_of_the_clone_is_left_alone_with_a_message(self):
        git(self.root, "config", "core.hooksPath", "elsewhere")
        r = self.install()
        self.assertEqual(git(self.root, "config", "--local", "core.hooksPath").stdout.strip(), "elsewhere")
        self.assertIn("core.hooksPath is 'elsewhere'", r.stdout)
        self.assertIn("check_tasks.py\" --pre-commit", r.stdout)

    def test_a_global_hooks_path_gets_the_same_message(self):
        git(self.root, "config", "--file", os.path.join(self.home, ".gitconfig"), "core.hooksPath", "/somewhere")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("core.hooksPath is '/somewhere'", r.stdout)
        self.assertIn("check_tasks.py\" --pre-commit", r.stdout)

    def test_an_invalid_mode_is_refused(self):
        write_config(self.root, 'install_mode = "sometimes"\n' + WORKSPACE_CONFIG)
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("install_mode", r.stderr)

    def test_the_default_mode_is_committed(self):
        write_config(self.root)
        self.install()
        self.assertTrue(os.path.exists(self.path(".claude/settings.json")))
        self.assertFalse(os.path.exists(self.path(".claude/settings.local.json")))


if __name__ == "__main__":
    unittest.main()
