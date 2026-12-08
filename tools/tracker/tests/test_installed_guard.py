"""The guards run exactly as the installers write their hook commands: no `--root`, `--tool` from the settings file.

A throw-away global guard repository `g` (its guard as `scripts/skills.sh install-hooks` writes it at user level) and
a repository `r` with its own config, installed by its own `install.py` (offered mode, throw-away HOME), and a fresh
worktree `wt` of it. A session runs the global guard and, when its start folder's Claude Code settings hold one,
that checkout's guard, each through the shell in the session's folder as Claude Code does.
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
from helpers import (FOLDER, TRACKER, WORKSPACE_CONFIG, claude_spawn, git, hookfiles, tasks,  # noqa: E402
                     write_config, write_file)

GRILLED = "Status: grilled (docs/S.md, Thomas 2026-12-01)\n"
R_CONFIG = ('install_mode = "offered"\nname = "own"\ndeciders = ["Thomas"]\n\n[[tasks]]\npath = "TASKS.md"\n'
            'prefix = "T-"\n')


def bash(command, cwd):
    return {"session_id": "s1", "transcript_path": "/tmp/t.jsonl", "cwd": cwd, "permission_mode": "default",
            "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}


class InstalledGuardTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = os.path.realpath(self._tmp.name)
        self.g, self.r, self.wt = (os.path.join(base, n) for n in ("g", "r", "wt"))
        home = os.path.join(base, "home")
        for d in (self.g, self.r, home):
            os.makedirs(d)
        # the global guard repository: a `new` workspace ticket W-2; project p's source repository is r
        write_config(self.g, WORKSPACE_CONFIG)
        write_file(self.g, "TASKS.md", tasks("- [ ] W-2 Ticket [status: new]"))
        write_file(self.g, "projects/p/TASKS.md", tasks())
        write_file(self.g, "local-paths.md", f"| Item | Local path |\n|---|---|\n| p (main) | `{self.r}` |\n")
        self.vendor(self.g)
        git(self.g, "init", "-q", "-b", "main")
        # r: a `new` ticket T-1 and T-7 merged on `side` but not reviewed
        write_config(self.r, R_CONFIG)
        write_file(self.r, "TASKS.md", tasks("- [ ] T-1 Ticket [status: new] (`docs/t/T-1.md`)",
                                             "- [ ] T-7 Ticket [status: merged abc1234 side 2026-12-01]"))
        write_file(self.r, "docs/t/T-1.md", "# T-1\n\nSpec: `docs/S.md`.\n")
        write_file(self.r, "docs/S.md", "# Spec\n\n" + GRILLED)
        self.vendor(self.r)
        git(self.r, "init", "-q", "-b", "main")
        git(self.r, "add", "-A")
        git(self.r, "commit", "-q", "-m", "init")
        env = {**os.environ, "HOME": home, "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run([sys.executable, os.path.join(self.r, FOLDER, "install.py"), self.r],
                              capture_output=True, text=True, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.r, "worktree", "add", "-q", "-b", "side", self.wt)
        # the user-level guard command of `scripts/skills.sh install-hooks`
        self.global_guard = f"python3 '{self.g}/{FOLDER}/guard.py' --tool claude"

    @staticmethod
    def vendor(repo):
        shutil.copytree(TRACKER, os.path.join(repo, FOLDER), ignore=shutil.ignore_patterns("tests", "__pycache__"))

    def session_guards(self, start):
        """The guard commands a Claude Code session started in `start` runs: the global one, and the guard entry of
        the Claude Code settings files of `start`, as written there."""
        commands = [self.global_guard]
        for name in hookfiles.CLAUDE_SETTINGS_FILES:
            path = os.path.join(start, name)
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    groups = json.load(f).get("hooks", {}).get("PreToolUse", [])
                commands += [h["command"] for grp in groups for h in grp["hooks"] if "guard.py" in h["command"]]
        return commands

    def judgements(self, start, event, project_dir=True):
        """How many guards of the session started in `start` refuse `event`; with `project_dir`, Claude Code's
        `CLAUDE_PROJECT_DIR` is `start`, else it is not set."""
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        if project_dir:
            env["CLAUDE_PROJECT_DIR"] = start
        count = 0
        for command in self.session_guards(start):
            done = subprocess.run(["bash", "-c", command], cwd=start, input=json.dumps(event), capture_output=True,
                                  text=True, env=env, timeout=30)
            self.assertEqual(done.returncode, 0, (command, done.stderr))
            count += '"deny"' in done.stdout
        return count

    def cases(self):
        """(name, session start folder, event, expected refusals with CLAUDE_PROJECT_DIR)."""
        return [
            ("the global guard's own repository, a new ticket", self.g, claude_spawn("Ticket: W-2", self.g), 1),
            ("r's own repository, a new ticket", self.r, claude_spawn("Ticket: T-1", self.r), 1),
            ("(a) wt session, merge in r", self.wt, bash(f"git -C {self.r} merge side", self.wt), 1),
            ("(b) r session, merge in wt", self.r, bash(f"git -C {self.wt} merge main", self.r), 1),
            ("(c) workspace session, project ticket", self.g, claude_spawn("Ticket: p T-1", self.g), 1),
        ]

    def test_the_installed_session_guard_is_installed_in_r_only(self):
        self.assertEqual(len(self.session_guards(self.r)), 2)
        self.assertEqual(len(self.session_guards(self.wt)), 1)
        self.assertNotIn("--root", " ".join(self.session_guards(self.r)))

    def test_exactly_one_guard_judges_with_the_sessions_project_dir(self):
        for name, start, event, expected in self.cases():
            with self.subTest(name):
                self.assertEqual(self.judgements(start, event), expected)

    def test_without_the_project_dir_every_case_is_judged(self):
        for name, start, event, _ in self.cases():
            with self.subTest(name):
                self.assertGreaterEqual(self.judgements(start, event, project_dir=False), 1)


if __name__ == "__main__":
    unittest.main()
