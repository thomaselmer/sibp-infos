"""Tests for `install.py`: the install command on temporary git repositories (no network, no user-level files).

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import (FOLDER, GUARD_COMMAND as GUARD_CMD, InstallFixture, claude_spawn,  # noqa: E402
                     codex_spawn, git, run_guard, tasks, write_config, write_file)
from hookfiles import TOP  # noqa: E402


try:
    import tomllib
except ImportError:  # Python before 3.11
    tomllib = None

CHECK_CMD = f'''python3 "{TOP}/{FOLDER}/check_tasks.py"'''
# The guard command the install writes per tool; GUARD_CMD is that of installs before the `--tool` argument.
NEW_GUARD_CMD = {tool: 'for d in "$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-superproject-working-tree '
                       '2>/dev/null)" "$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel 2>/dev/null)"; '
                       f'do [ -n "$d" ] && [ -f "$d/{FOLDER}/guard.py" ] && exec python3 "$d/{FOLDER}/guard.py" '
                       f'--tool {tool}; done; echo "tracker hook: {FOLDER}/guard.py not found in the session '
                       'repository; the command is not guarded" >&2'
                 for tool in ("claude", "codex")}
NEW_CHECK_CMD = ('for d in "$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-superproject-working-tree '
                 '2>/dev/null)" "$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel 2>/dev/null)"; '
                 f'do [ -n "$d" ] && [ -f "$d/{FOLDER}/check_tasks.py" ] && exec python3 "$d/{FOLDER}/check_tasks.py" '
                 f'--group-specs --warnings; done; echo "tracker hook: {FOLDER}/check_tasks.py not found in the '
                 'session repository; task lists not checked" >&2')
MINE = ("[[hooks.PreToolUse]]\nmatcher = \"Edit\"\n[[hooks.PreToolUse.hooks]]\ntype = \"command\"\n"
        "command = 'echo mine'\n\n")


class InstallTest(InstallFixture):
    def codex_config_or_skip(self):
        if tomllib is None:
            self.skipTest("tomllib (Python 3.11+) not available; TOML not parsed")
        return self.read(".codex/config.toml")

    def codex_groups(self, event):
        """(matcher, [commands]) per group of <event> in the repository's Codex config."""
        config = tomllib.loads(self.codex_config_or_skip())
        return [(g.get("matcher"), [h["command"] for h in g.get("hooks", [])]) for g in config["hooks"][event]]

    def snapshot(self):
        return {rel: self.read(rel) for rel in (".claude/settings.json", ".codex/config.toml", ".githooks/pre-commit")
                if os.path.exists(self.path(rel))}

    def test_writes_claude_settings_with_guard_and_session_start(self):
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        hooks = json.loads(self.read(".claude/settings.json"))["hooks"]
        guard = hooks["PreToolUse"][0]
        self.assertEqual(guard["matcher"], "Agent|Workflow|Bash")
        self.assertIn(f"{FOLDER}/guard.py", guard["hooks"][0]["command"])
        start = hooks["SessionStart"][0]
        self.assertEqual(start["matcher"], "startup|resume")
        self.assertIn(f"{FOLDER}/check_tasks.py", start["hooks"][0]["command"])

    def test_writes_codex_config(self):
        self.install()
        text = self.read(".codex/config.toml")
        self.assertIn("[[hooks.PreToolUse]]", text)
        self.assertIn('matcher = "spawn_agent|Agent|Bash"', text)
        self.assertIn("[[hooks.SessionStart]]", text)
        self.assertIn(f"{FOLDER}/guard.py", text)
        self.assertIn(f"{FOLDER}/check_tasks.py", text)
        tomllib.loads(self.codex_config_or_skip())

    def test_commands_refer_to_the_folder_relative_to_the_top_level(self):
        self.install()
        text = self.read(".claude/settings.json") + self.read(".codex/config.toml") + self.read(".githooks/pre-commit")
        self.assertNotIn(self.root, text)
        self.assertNotIn(self.home, text)

    def test_commands_work_from_a_subfolder_and_a_vendored_path(self):
        shutil.rmtree(self.path(FOLDER))
        self.vendor("tools/tracker")
        self.install()
        cmd = json.loads(self.read(".claude/settings.json"))["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertIn("tools/tracker/guard.py", cmd)
        sub = self.path("docs")
        os.makedirs(sub)
        r = subprocess.run(["sh", "-c", cmd], cwd=sub, input='{"tool_name":"Read","tool_input":{},"cwd":"."}',
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    def test_session_start_check_reports_one_line_per_not_grilled_spec(self):
        self.install()
        write_file(self.root, "docs/Draft.md", "Status: draft\n")
        write_file(self.root, "TASKS.md", "# Tasks\n\n## In progress\n\n## Blocked\n\n## Open\n" + "".join(
            f"- [ ] W-{n} T{n} [status: ready] spec `docs/Draft.md`\n" for n in (1, 2, 3)) + "\n## Done\n")
        cmd = json.loads(self.read(".claude/settings.json"))["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        r = subprocess.run(["sh", "-c", cmd], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.stdout.count("Draft.md"), 1, r.stdout + r.stderr)
        self.assertIn("3 tickets", r.stdout)

    def test_session_start_check_reports_task_problems_as_warnings(self):
        self.install()
        write_file(self.root, "TASKS.md", "# Tasks\n\n## Open\n- [ ] W-1 One\n- [ ] W-1 Again\n")
        for name in (".claude/settings.json", ".codex/config.toml"):
            text = self.read(name)
            cmd = (json.loads(text)["hooks"]["SessionStart"][0]["hooks"][0]["command"] if name.endswith(".json")
                   else tomllib.loads(self.codex_config_or_skip())["hooks"]["SessionStart"][0]["hooks"][0]["command"])
            r = subprocess.run(["sh", "-c", cmd], cwd=self.root, capture_output=True, text=True)
            self.assertIn("warning: duplicate ID W-1", r.stdout, r.stderr)
            self.assertNotIn("error", r.stdout)

    def test_sets_hooks_path_for_the_clone(self):
        self.install()
        self.assertEqual(git(self.root, "config", "--local", "core.hooksPath").stdout.strip(), ".githooks")
        self.assertTrue(os.access(self.path(".githooks/pre-commit"), os.X_OK))

    def test_an_existing_git_hooks_pre_commit_keeps_the_hooks_path_unset(self):
        write_file(self.root, ".git/hooks/pre-commit", "#!/bin/sh\necho mine\n")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(self.root, "config", "--local", "core.hooksPath", check=False).stdout.strip(), "")
        self.assertIn(".git/hooks/pre-commit", r.stdout)
        self.assertIn(".githooks/pre-commit", r.stdout)
        self.assertIn("by hand", r.stdout)

    def test_a_different_hooks_path_is_left_alone_with_a_message(self):
        git(self.root, "config", "--local", "core.hooksPath", "my-hooks")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(self.root, "config", "--local", "core.hooksPath").stdout.strip(), "my-hooks")
        self.assertIn("'my-hooks'", r.stdout)
        self.assertIn("left alone", r.stdout)

    def test_pre_commit_hook_refuses_a_bad_commit_and_allows_a_good_one(self):
        self.install()
        write_file(self.root, "TASKS.md", "# Tasks\n\n## In progress\n\n## Blocked\n\n## Open\n\n## Done\n")
        git(self.root, "add", "-A")
        self.assertEqual(git(self.root, "commit", "-q", "-m", "ok", check=False).returncode, 0)
        write_file(self.root, "TASKS.md", "# Tasks\n\n## Open\n- [ ] W-1 x [status: ready]\n")
        git(self.root, "add", "TASKS.md")
        bad = git(self.root, "commit", "-q", "-m", "bad", check=False)
        self.assertNotEqual(bad.returncode, 0, bad.stdout + bad.stderr)

    def test_prints_the_codex_trust_step_on_every_run(self):
        self.assertIn("/hooks", self.install().stdout)
        self.assertIn("/hooks", self.install().stdout)

    def test_second_run_changes_nothing(self):
        self.install()
        before = self.snapshot()
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(len(json.loads(before[".claude/settings.json"])["hooks"]["PreToolUse"]), 1)
        self.assertEqual(before[".codex/config.toml"].count("[[hooks.PreToolUse]]"), 1)

    def test_a_file_whose_entries_are_current_is_not_rewritten(self):
        self.install()
        compact = json.dumps(json.loads(self.read(".claude/settings.json")), separators=(",", ":"))
        write_file(self.root, ".claude/settings.json", compact)
        codex = self.read(".codex/config.toml") + "x   =   1\n"
        write_file(self.root, ".codex/config.toml", codex)
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read(".claude/settings.json"), compact)
        self.assertEqual(self.read(".codex/config.toml"), codex)

    def test_other_entries_are_kept(self):
        write_file(self.root, ".claude/settings.json", json.dumps({
            "permissions": {"allow": ["Bash(ls)"]},
            "hooks": {"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "echo mine"}]}]}}))
        write_file(self.root, ".codex/config.toml", 'model = "x"\n\n[[hooks.PreToolUse]]\nmatcher = "Edit"\n'
                   '[[hooks.PreToolUse.hooks]]\ntype = "command"\ncommand = \'echo mine\'\n')
        self.install()
        self.install()
        s = json.loads(self.read(".claude/settings.json"))
        self.assertEqual(s["permissions"], {"allow": ["Bash(ls)"]})
        cmds = [h["command"] for g in s["hooks"]["PreToolUse"] for h in g["hooks"]]
        self.assertEqual(cmds[0], "echo mine")
        self.assertEqual(len(cmds), 2)
        toml = self.read(".codex/config.toml")
        self.assertIn('model = "x"', toml)
        self.assertIn("echo mine", toml)
        self.assertEqual(self.guard_commands()[1], [NEW_GUARD_CMD["codex"]])

    def guard_commands(self):
        """(Claude Code, Codex) guard commands of the repository's settings files."""
        claude = json.loads(self.read(".claude/settings.json"))["hooks"]["PreToolUse"]
        return ([h["command"] for g in claude for h in g["hooks"] if "guard.py" in h["command"]],
                [c for _, commands in self.codex_groups("PreToolUse") for c in commands if "guard.py" in c])

    def test_the_guard_command_names_the_tool_of_its_settings_file(self):
        self.install()
        self.assertEqual(self.guard_commands(), ([NEW_GUARD_CMD["claude"]], [NEW_GUARD_CMD["codex"]]))

    def test_an_old_guard_entry_without_the_tool_is_replaced_not_duplicated(self):
        write_file(self.root, ".claude/settings.json", json.dumps({"hooks": {"PreToolUse": [
            {"matcher": "Agent|Workflow|Bash", "hooks": [{"type": "command", "command": GUARD_CMD}]}]}}))
        write_file(self.root, ".codex/config.toml", "[[hooks.PreToolUse]]\nmatcher = \"spawn_agent|Agent|Bash\"\n"
                   f"[[hooks.PreToolUse.hooks]]\ntype = \"command\"\ncommand = '{GUARD_CMD}'\n")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(".claude/settings.json: guard updated", r.stdout)
        self.assertEqual(self.guard_commands(), ([NEW_GUARD_CMD["claude"]], [NEW_GUARD_CMD["codex"]]))

    def test_an_old_session_start_check_is_replaced_not_duplicated(self):
        old = f'{CHECK_CMD} --group-specs --warnings'
        write_file(self.root, ".claude/settings.json", json.dumps({"hooks": {"SessionStart": [
            {"matcher": "startup|resume", "hooks": [{"type": "command", "command": old}]}]}}))
        self.assertEqual(self.install().returncode, 0)
        groups = json.loads(self.read(".claude/settings.json"))["hooks"]["SessionStart"]
        self.assertEqual([h["command"] for g in groups for h in g["hooks"]], [NEW_CHECK_CMD])

    def test_a_changed_command_is_updated_not_duplicated(self):
        old = f'python3 "$(git rev-parse --show-toplevel)/old/{FOLDER}/guard.py"'
        write_file(self.root, ".claude/settings.json", json.dumps({"hooks": {"PreToolUse": [
            {"matcher": "Agent", "hooks": [{"type": "command", "command": old}]}]}}))
        self.install()
        groups = json.loads(self.read(".claude/settings.json"))["hooks"]["PreToolUse"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["matcher"], "Agent|Workflow|Bash")
        self.assertNotIn("old/", groups[0]["hooks"][0]["command"])

    def test_a_moved_folder_replaces_its_entries_and_its_pre_commit_hook(self):
        self.install()
        os.makedirs(self.path("tools"))
        shutil.move(self.path(FOLDER), self.path("tools/tracker"))
        self.folder = "tools/tracker"
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("not written by", r.stdout)
        files = self.snapshot()
        for event in ("PreToolUse", "SessionStart"):
            groups = json.loads(files[".claude/settings.json"])["hooks"][event]
            self.assertEqual(len(groups), 1, event)
            self.assertIn("tools/tracker/", groups[0]["hooks"][0]["command"])
            self.assertEqual(files[".codex/config.toml"].count(f"[[hooks.{event}]]"), 1, event)
        for text in files.values():
            self.assertNotIn("scripts/tracker", text)
        self.assertIn("tools/tracker/check_tasks.py", files[".githooks/pre-commit"])
        self.install()
        self.assertEqual(self.snapshot(), files)

    def test_codex_entry_of_another_event_is_not_taken_for_ours(self):
        write_file(self.root, ".codex/config.toml", "[[hooks.Stop]]\nmatcher = \"x\"\n[[hooks.Stop.hooks]]\n"
                   f"type = \"command\"\ncommand = '{CHECK_CMD}'\n")
        self.install()
        self.assertEqual(self.codex_groups("Stop"), [("x", [CHECK_CMD])])
        [(matcher, commands)] = self.codex_groups("SessionStart")
        self.assertEqual(matcher, "startup|resume")
        self.assertIn("check_tasks.py", commands[0])

    def test_codex_entry_without_matcher_gets_one_and_the_group_before_keeps_its_own(self):
        write_file(self.root, ".codex/config.toml", MINE + "[[hooks.PreToolUse]]\n[[hooks.PreToolUse.hooks]]\n"
                   f"type = \"command\"\ncommand = '{GUARD_CMD}'\n")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.codex_groups("PreToolUse"),
                         [("Edit", ["echo mine"]), ("spawn_agent|Agent|Bash", [NEW_GUARD_CMD["codex"]])])

    def test_indented_codex_entry_is_updated_not_duplicated(self):
        write_file(self.root, ".codex/config.toml", "[[hooks.PreToolUse]]\n  matcher = \"Agent\"\n"
                   f"  [[hooks.PreToolUse.hooks]]\n  type = \"command\"\n  command = '{GUARD_CMD}'\n")
        self.install()
        self.assertEqual(self.codex_groups("PreToolUse"), [("spawn_agent|Agent|Bash", [NEW_GUARD_CMD["codex"]])])
        before = self.snapshot()
        self.install()
        self.assertEqual(self.snapshot(), before)

    def test_invalid_codex_config_is_refused_and_nothing_is_written(self):
        if tomllib is None:
            self.skipTest("tomllib (Python 3.11+) not available; TOML not parsed")
        write_file(self.root, ".codex/config.toml", "model = \n")
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertIn(".codex/config.toml", r.stderr)
        self.assertEqual(self.read(".codex/config.toml"), "model = \n")
        self.assertFalse(os.path.exists(self.path(".claude/settings.json")))

    def test_a_foreign_pre_commit_hook_is_left_alone_with_a_message(self):
        write_file(self.root, ".githooks/pre-commit", "#!/bin/sh\necho mine\n")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read(".githooks/pre-commit"), "#!/bin/sh\necho mine\n")
        self.assertIn("pre-commit", r.stdout)
        self.assertIn("not written by", r.stdout)
        self.assertIn(f"{FOLDER}/check_tasks.py", self.read(".claude/settings.json"))

    def test_works_whether_the_written_files_are_committed_or_not(self):
        self.install()
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "tooling", "--no-verify")
        before = self.snapshot()
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.snapshot(), before)
        # a fresh clone has the committed files; installing there only sets the clone's hooks path
        clone = os.path.join(self.home, "clone")
        git(self.root, "clone", "-q", self.root, clone)
        self.assertEqual(git(clone, "config", "--local", "core.hooksPath", check=False).stdout.strip(), "")
        env = {**os.environ, "HOME": self.home}
        r = subprocess.run([sys.executable, os.path.join(clone, FOLDER, "install.py"), clone],
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(clone, "config", "--local", "core.hooksPath").stdout.strip(), ".githooks")
        self.assertIn("/hooks", r.stdout)  # the clone's Codex has not trusted the committed hooks yet
        with open(os.path.join(clone, ".githooks/pre-commit"), encoding="utf-8") as f:
            self.assertEqual(f.read(), before[".githooks/pre-commit"])

    def test_the_global_guard_steps_aside_where_the_install_wrote_the_claude_code_guard_of_the_sessions_checkout(self):
        write_file(self.root, "projects/p/TASKS.md", tasks("- [ ] T-1 Ticket [status: new]"))
        claude, codex = claude_spawn("Ticket: p T-1", self.root), codex_spawn({"message": "Ticket: p T-1"}, self.root)
        with tempfile.TemporaryDirectory() as other:  # the global guard's own repository, elsewhere
            write_config(other)

            def global_guard(event):  # a session started in the installed checkout
                return run_guard(other, event, start=self.root)

            self.assertTrue(global_guard(claude))
            self.assertEqual(self.install().returncode, 0)
            self.assertEqual(global_guard(claude), "")
            self.assertTrue(global_guard(codex))  # a Codex session names no checkout of its own: judged
            os.remove(self.path(".claude/settings.json"))
            self.assertIn("T-1", global_guard(claude))  # the Codex config's entry does not count for Claude Code

    def test_refuses_a_folder_that_is_no_repository(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.install(d)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not a git repository", r.stdout + r.stderr)

    def test_refuses_a_repository_that_does_not_hold_the_tool_folder(self):
        with tempfile.TemporaryDirectory() as d:
            git(d, "init", "-q")
            r = self.install(d)
            self.assertEqual(r.returncode, 1)
            self.assertIn("inside", r.stdout + r.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, ".claude")))

    def test_refuses_a_folder_path_with_quotes_or_shell_characters(self):
        for folder in ("tools/it's", 'tools/a"b', "tools/a`b", "tools/a$b", "tools/a\\b"):
            with self.subTest(folder=folder):
                shutil.rmtree(self.path(self.folder.split("/")[0]))
                self.vendor(folder)
                r = self.install()
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("character", r.stderr)
                self.assertEqual(self.snapshot(), {})

    def test_an_unreadable_settings_file_is_not_overwritten(self):
        write_file(self.root, ".claude/settings.json", "{not json")
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.read(".claude/settings.json"), "{not json")


if __name__ == "__main__":
    unittest.main()
