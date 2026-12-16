"""Tests for a single-file repository: one TASKS.md, `T-` IDs only, two deciders (the layout of paragraph-82b).

Checker (full), pre-commit check and guard are driven from outside, as in the workspace-layout tests.
Run from the tracker folder: python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers  # noqa: E402
from helpers import (GUARD, claude_spawn, git, guard_process, run_check,  # noqa: E402
                     write_config, write_file)

SINGLE_CONFIG = """\
name = "solo-repo"
deciders = ["Andreas", "Thomas"]

[[tasks]]
path = "TASKS.md"
prefix = "T-"
"""
# The spec entries the tickets name (`Spec: T-90` grilled, `Spec: T-91` not), after the tickets so line numbers hold.
SPEC_ENTRIES = ("- [ ] T-90 The spec [spec: grilled (reviewed, Thomas 2026-11-30)]", "- [ ] T-91 A draft [spec: new]")


def tasks(*lines):
    return helpers.tasks(*lines, *SPEC_ENTRIES)
OVERRIDE = '[override: {who} 2026-12-01 "go"]'


class SingleFileCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self._tmp.name, "repo")
        self.elsewhere = os.path.join(self._tmp.name, "elsewhere")
        os.makedirs(self.elsewhere)
        write_config(self.root, SINGLE_CONFIG)

    def tearDown(self):
        self._tmp.cleanup()

    @staticmethod
    def reason(out):
        """The text of the guard's deny JSON `out`."""
        return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]

    def git(self, *args):
        return git(self.root, *args)


class SessionStartTest(SingleFileCase):  # W-127
    def test_the_only_task_file_counts_without_a_named_session(self):
        for count, told in ((5, 0), (6, 1)):
            with self.subTest(count=count):
                write_file(self.root, "TASKS.md", tasks(*(f"- [ ] T-{n} " + "a" * 300 for n in range(1, count + 1))))
                out = run_check(self.root, "--group-specs", "--warnings").stdout
                self.assertEqual(out.count("reword"), told, out)
                self.assertEqual(out.count("characters (limit 300)"), 0 if told else 5)
                self.assertEqual(out.count("Andreas or Thomas"), told)


class FullCheckTest(SingleFileCase):
    def check(self, *lines):
        write_file(self.root, "TASKS.md", tasks(*lines))
        r = run_check(self.root)
        return r.returncode, r.stdout + r.stderr

    def test_clean_file_with_both_deciders_passes(self):
        code, out = self.check(
            "- [ ] T-1 A — Spec: T-90 [status: accepted Andreas 91101c3 2026-12-01]",
            "- [ ] T-2 B — Spec: T-90 [status: accepted Thomas 91101c3 2026-12-01]",
            "- [ ] T-3 C " + OVERRIDE.format(who="Thomas"))
        self.assertEqual((code, out), (0, ""))

    def test_accepted_by_unlisted_name_is_reported(self):
        code, out = self.check("- [ ] T-1 A — Spec: T-90 [status: accepted Maria 2026-12-01]")
        self.assertIn("TASKS.md:8: error: T-1: wrong evidence for 'accepted'", out)
        self.assertIn("Andreas|Thomas", out)

    def test_accepted_by_unlisted_name_names_the_repository(self):
        code, out = self.check("- [ ] T-1 A — Spec: T-90 [status: accepted Maria 2026-12-01]")
        self.assertIn("solo-repo", out)

    def test_override_by_unlisted_name_is_reported_with_deciders_and_repository(self):
        code, out = self.check("- [ ] T-1 A " + OVERRIDE.format(who="Maria"))
        self.assertIn("error: T-1: override must read", out)
        self.assertIn("Andreas|Thomas", out)
        self.assertIn("solo-repo", out)


class PreCommitTest(SingleFileCase):
    def setUp(self):
        super().setUp()
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        write_file(self.root, "TASKS.md", tasks("- [ ] T-1 Task — Spec: T-91"))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "c")

    def pre_commit(self, line):
        write_file(self.root, "TASKS.md", tasks(line))
        self.git("add", "-A")
        r = run_check(self.root, "--pre-commit")
        return r.returncode, r.stdout + r.stderr

    def test_move_to_ready_with_either_deciders_override_passes(self):
        for who in ("Andreas", "Thomas"):
            line = "- [ ] T-1 Task — Spec: T-91 [status: ready] " + OVERRIDE.format(who=who)
            self.assertEqual(self.pre_commit(line), (0, ""), who)

    def test_override_by_unlisted_name_is_refused_naming_deciders_and_repository(self):
        line = "- [ ] T-1 Task — Spec: T-91 [status: ready] " + OVERRIDE.format(who="Maria")
        code, out = self.pre_commit(line)
        self.assertEqual(code, 1)
        self.assertIn("Andreas|Thomas", out)
        self.assertIn("solo-repo", out)

    def test_accepted_by_unlisted_name_is_refused_naming_deciders_and_repository(self):
        code, out = self.pre_commit("- [ ] T-1 Task — Spec: T-90 [status: accepted Maria 2026-12-01]")
        self.assertEqual(code, 1)
        self.assertIn("Andreas|Thomas", out)
        self.assertIn("solo-repo", out)

    def test_refusal_of_a_backward_move_names_both_deciders(self):
        self.pre_commit("- [ ] T-1 Task — Spec: T-90 [status: ready]")
        self.git("commit", "-q", "-m", "ready")
        code, out = self.pre_commit("- [ ] T-1 Task — Spec: T-90 [status: new]")
        self.assertEqual(code, 1)
        self.assertIn("Andreas or Thomas", out)


class GuardTest(SingleFileCase):
    def guard(self, prompt):
        event = claude_spawn(prompt, self.elsewhere)
        r = subprocess.run([sys.executable, GUARD, "--root", self.root], input=json.dumps(event),
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def entry(self, marker):
        write_file(self.root, "TASKS.md", tasks(f"- [ ] T-1 Ticket [status: ready] {marker} — Spec: T-91"))

    def test_ticket_with_grilled_spec_passes(self):
        write_file(self.root, "TASKS.md", tasks("- [ ] T-1 Ticket [status: ready] — Spec: T-90"))
        self.assertEqual(self.guard("Ticket: T-1"), "")

    def test_override_of_either_decider_is_honoured(self):
        for who in ("Andreas", "Thomas"):
            self.entry(OVERRIDE.format(who=who))
            self.assertEqual(self.guard("Ticket: T-1"), "", who)

    def test_override_of_an_unlisted_name_is_not_honoured(self):
        self.entry(OVERRIDE.format(who="Maria"))
        out = self.guard("Ticket: T-1")
        self.assertTrue(out)
        self.assertIn("Andreas or Thomas", self.reason(out))

    def test_accepted_by_an_unlisted_name_is_not_honoured(self):
        self.entry("[status: accepted Maria 2026-12-01]")
        out = self.guard("Ticket: T-1")
        self.assertTrue(out)
        self.assertIn("T-1", self.reason(out))

    def test_w_id_has_no_entry_and_the_refusal_names_the_repository(self):
        write_file(self.root, "TASKS.md", tasks("- [ ] T-1 Ticket"))
        reason = self.reason(self.guard("Ticket: W-1"))
        self.assertIn("W-1", reason)
        self.assertIn("no entry", reason)
        self.assertIn("solo-repo", reason)

    def test_ticket_line_resolves_in_the_single_file(self):
        write_file(self.root, "TASKS.md", tasks("- [ ] T-1 Plain fix"))
        reason = self.reason(self.guard("Ticket: T-1"))
        self.assertIn("T-1", reason)
        self.assertIn("plain task", reason)


class OwnConfigTest(SingleFileCase):
    def test_spawn_and_merge_in_another_repository_are_judged_with_its_config(self):
        own = os.path.join(self._tmp.name, "own")
        os.makedirs(own)
        git(own, "init", "-q", "-b", "main")
        write_config(own)  # the workspace layout, decider Andreas
        write_file(own, "projects/p/TASKS.md", tasks("- [ ] T-1 Ticket [status: new]",
                                                     "- [ ] T-7 Ticket [status: merged abc1234 main 2026-12-01]"))
        for event, tid in ((claude_spawn("Ticket: T-1", own), "T-1"),
                           ({"tool_name": "Bash", "cwd": own, "tool_input": {"command": "git merge topic"}}, "T-7")):
            reason = self.reason(guard_process(self.root, json.dumps(event)).stdout)
            self.assertTrue(reason.startswith("ws guard ("), reason)
            self.assertIn(tid, reason)


if __name__ == "__main__":
    unittest.main()
