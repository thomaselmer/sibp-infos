"""Tests for guard.py: hook JSON on stdin, deny JSON or nothing on stdout.

Each test builds a throw-away workspace (TASKS.md, ticket docs, specs, local-paths.md) and feeds the guard the
PreToolUse JSON of Claude Code or Codex. Run from the tracker folder: python3 -m unittest discover -s tests
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from helpers import (GUARD, WORKSPACE_CONFIG, add_tracker, claude_spawn, codex_spawn, git, guard_process, write_config,
                     write_file)

GRILLED = "[spec: grilled (docs/Design.md, Andreas 2026-11-30)]"
SPEC_ID = "T-99"   # the spec entry every fixture ticket names (`Spec: T-99`, W-112)


def spec_entry(marker=GRILLED, tid=SPEC_ID):
    """The spec's own entry with its `[spec: …]` marker; the fixture tickets name it."""
    return f"- [ ] {tid} The spec {marker} (`docs/S.md`)"


def tasks_text(*entries, spec=GRILLED):
    """A task file with `entries` under Open after the spec entry T-99 (marker `spec`)."""
    return "# Tasks\n\n## Open\n" + "".join(e + "\n" for e in (spec_entry(spec),) + entries)
OWN_CONFIG = 'name = "own"\ndeciders = ["Thomas"]\n\n[[tasks]]\npath = "TASKS.md"\nprefix = "T-"\n'


class GuardCase(unittest.TestCase):
    """Throw-away workspace and the guard runner; the test classes below add the checks."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self._tmp.name, "ws")
        self.elsewhere = os.path.join(self._tmp.name, "elsewhere")
        os.makedirs(self.elsewhere)
        write_config(self.root)
        self.write("TASKS.md", "# Tasks\n\n## Open\n- [ ] W-1 Plain workspace task\n")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        return write_file(self.root, rel, text)

    def project(self, name, *entries, spec=GRILLED):
        """projects/<name>/TASKS.md with the entries and the spec entry T-99 carrying `spec`, which they name."""
        self.write(f"projects/{name}/TASKS.md", tasks_text(*entries, spec=spec))

    def ticket(self, tid, marker="", extra=""):
        return f"- [ ] {tid} Ticket {marker}{extra} (`docs/t/{tid}.md`) — Spec: {SPEC_ID}"

    def guard(self, event, raw=None):
        """The guard's stdout for `event` (or the text `raw`)."""
        r = guard_process(self.root, raw if raw is not None else json.dumps(event))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def assertAllowed(self, out):
        self.assertEqual(out, "", f"expected the spawn to pass silently; got: {out}")

    def assertDenied(self, out, *words):
        self.assertTrue(out, "expected a deny, got nothing")
        data = json.loads(out)
        hso = data["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "PreToolUse")
        self.assertEqual(hso["permissionDecision"], "deny")
        for w in words:
            self.assertIn(w, hso["permissionDecisionReason"])
        return hso["permissionDecisionReason"]


class GuardTest(GuardCase):
    # --- Claude Code shape --------------------------------------------------------------------------------------

    def test_ready_ticket_with_grilled_spec_passes_silently(self):
        self.project("p", self.ticket("T-1", "[status: ready]"))
        self.assertAllowed(self.guard(claude_spawn("Do it.\nTicket: T-1\n", self.elsewhere)))

    def test_ticket_with_status_new_is_refused_with_ticket_rule_and_way_forward(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "new", "ready")
        self.assertIn("Andreas", reason)
        self.assertIn("override", reason)

    def test_refusals_carry_the_name_from_the_config(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1")
        self.assertTrue(reason.startswith("ws guard ("), reason)

    def test_plain_task_without_status_is_refused(self):
        self.project("p", "- [ ] T-1 Plain fix")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "no status")

    def test_the_refusal_for_a_plain_task_says_a_reviewer_carries_no_ticket_line(self):  # W-108 scenario 4
        self.project("p", "- [ ] T-1 Plain fix", self.ticket("T-2", "[status: new]"))
        hint = "a reviewer or research prompt carries no `Ticket:` line"
        self.assertDenied(self.guard(claude_spawn("Review.\nTicket: T-1", self.elsewhere)), hint)
        self.assertNotIn(hint, self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.elsewhere))))

    def test_ready_ticket_with_confirmed_diagnosis_passes(self):
        # W-104: a /diagnosing-bugs fix whose diagnosis Andreas confirmed needs no grilled spec.
        self.project("p", self.ticket("T-1", "[status: ready]"),
                     spec="[spec: diagnosed (TASKS.md T-1, Andreas 2026-12-14)]")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)))

    def test_ready_ticket_with_ungrilled_spec_is_refused(self):
        self.project("p", self.ticket("T-1", "[status: ready]"), spec="[spec: new]")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "not grilled", SPEC_ID)

    def test_ready_ticket_without_a_spec_is_refused(self):
        self.write("projects/p/TASKS.md", "# Tasks\n\n## Open\n- [ ] T-1 Ticket [status: ready]\n")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "no spec")

    def test_ready_ticket_whose_spec_entry_is_missing_is_refused(self):
        self.write("projects/p/TASKS.md", "# Tasks\n\n## Open\n" + self.ticket("T-1", "[status: ready]") + "\n")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "not found")

    def test_later_statuses_pass(self):
        self.project("p", self.ticket("T-1", "[status: merged 91101c3 feature/x 2026-11-30]"),
                     self.ticket("T-2", "[status: reviewed docs/reviews/T-2_Review.md abc1234 2026-11-30]"),
                     self.ticket("T-3", "[status: accepted Andreas abc1234 2026-11-30]"))
        for tid in ("T-1", "T-2", "T-3"):
            self.assertAllowed(self.guard(claude_spawn(f"Ticket: {tid}", self.elsewhere)))

    # --- blockers (W-68) ---------------------------------------------------------------------------------------

    def test_ticket_whose_blocker_is_reviewed_accepted_or_done_passes(self):
        self.project("p", self.ticket("T-1", "[status: reviewed docs/reviews/T-1_Review.md abc1234 2026-11-30]"),
                     self.ticket("T-2", "[status: accepted Andreas abc1234 2026-11-30]"),
                     self.ticket("T-5", "[status: ready]") + " \u2014 Blocked by: T-1, T-2, T-3, T-4")
        with open(os.path.join(self.root, "projects/p/TASKS.md"), "a") as f:
            f.write("## Done\n- [x] T-3 Old \u2014 done 2026-11-01 \u2014 ok\n")
        self.write("projects/p/TASKS_Done.md", "# Done\n\n- [x] T-4 Older \u2014 done 2026-10-01 \u2014 ok\n")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-5", self.elsewhere)))

    def test_ticket_whose_blocker_is_only_merged_is_refused_naming_blocker_and_status(self):
        self.project("p", self.ticket("T-1", "[status: merged 91101c3 feature/x 2026-11-30]"),
                     self.ticket("T-2", "[status: ready]") + " \u2014 Blocked by: T-1")
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)), "T-2", "T-1", "'merged'",
                                   "reviewed")
        self.assertIn("override", reason)

    def test_ticket_whose_blocker_is_an_open_plain_task_is_refused(self):
        self.project("p", "- [ ] T-1 Plain fix", self.ticket("T-2", "[status: ready]") + " \u2014 Blocked by: T-1")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)), "T-2", "T-1", "open")

    def test_ticket_with_a_missing_or_invalid_blocker_is_refused(self):
        for item, word in (("T-9", "does not exist"), ("`T-9`", "not an ID"), ("T-2", "itself")):
            with self.subTest(item=item):
                self.project("p", self.ticket("T-2", "[status: ready]") + f" \u2014 Blocked by: {item}")
                self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)), "T-2", word)

    def test_override_lets_a_ticket_with_an_unfinished_blocker_pass(self):
        self.project("p", self.ticket("T-1", "[status: new]"),
                     self.ticket("T-2", "[status: ready]", ' [override: Andreas 2026-11-30 "go"]')
                     + " \u2014 Blocked by: T-1")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)))

    def test_override_in_the_entry_lets_a_plain_task_pass(self):
        self.project("p", '- [ ] T-1 Plain fix [override: Andreas 2026-11-30 "spawn it anyway"]')
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)))

    def test_override_lets_a_ticket_with_an_ungrilled_spec_pass(self):
        self.project("p", self.ticket("T-1", "[status: ready]", ' [override: Andreas 2026-11-30 "go"]'),
                     spec="[spec: new]")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)))

    def test_malformed_override_does_not_count(self):
        self.project("p", "- [ ] T-1 Plain fix [override: please]")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1")

    def test_spawn_without_ticket_line_passes(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.assertAllowed(self.guard(claude_spawn("Look up where T-1 is mentioned.", self.elsewhere)))

    def test_unknown_ticket_is_refused(self):
        self.project("p", self.ticket("T-1", "[status: ready]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-7", self.elsewhere)), "T-7", "no entry")

    def test_workspace_ticket_is_looked_up_in_the_root_tasks(self):
        self.write("TASKS.md", f"# Tasks\n\n## Open\n- [ ] W-1 Plain\n- [ ] W-3 Spec {GRILLED}\n"
                               "- [ ] W-2 T [status: ready] (`docs/t/W-2.md`) — Spec: W-3\n")
        self.assertAllowed(self.guard(claude_spawn("Ticket: W-2", self.elsewhere)))
        self.assertDenied(self.guard(claude_spawn("Ticket: W-1", self.elsewhere)), "W-1", "no status")

    def test_every_ticket_line_in_the_prompt_is_checked(self):
        self.project("p", self.ticket("T-1", "[status: ready]"), self.ticket("T-2", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1\nTicket: T-2", self.elsewhere)), "T-2")

    def test_workflow_tool_is_checked_in_nested_input(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        event = claude_spawn("", self.elsewhere, tool="Workflow")
        event["tool_input"] = {"script": "run", "args": {"steps": [{"prompt": "x\nTicket: T-1"}]}}
        self.assertDenied(self.guard(event), "T-1")

    def test_the_cheap_path_imports_neither_subprocess_nor_tasklib_nor_hookfiles_nor_argparse(self):
        probe = ("import runpy, sys\n"
                 "sys.argv = sys.argv[1:]\n"
                 "try:\n    runpy.run_path(sys.argv[0], run_name='__main__')\nexcept SystemExit:\n    pass\n"
                 "print(sorted(m for m in ('subprocess', 'tasklib', 'hookfiles', 'argparse') if m in sys.modules))\n")
        events = (bash_event("ls -la && git status", self.elsewhere),
                  claude_spawn("No ticket line here.", self.elsewhere),
                  {"tool_name": "Read", "tool_input": {"file_path": "x"}, "cwd": self.elsewhere})
        for event in events:
            for args in ([], ["--tool", "claude"], ["--tool", "codex"], ["--root", self.root],
                         ["--root", self.root, "--tool", "codex"]):  # without --root: as the installers write it
                r = subprocess.run([sys.executable, "-c", probe, GUARD, *args], input=json.dumps(event),
                                   capture_output=True, text=True, timeout=30)
                self.assertEqual(r.stdout, "[]\n", (event["tool_name"], args, r.stdout, r.stderr))

    def test_a_call_loads_only_the_topic_modules_it_needs(self):
        probe = ("import runpy, sys\n"
                 "sys.argv = sys.argv[1:]\n"
                 "try:\n    runpy.run_path(sys.argv[0], run_name='__main__')\nexcept SystemExit:\n    pass\n"
                 "print(*sorted(m for m in sys.modules if m.startswith('guard_')), file=sys.stderr)\n")
        tracker = os.path.join(self._tmp.name, "ws-tracker", "TASKS.md")
        reading = "guard_repos guard_shell"
        cases = (("a plain command", bash_event("ls -la && git status > out.txt", self.elsewhere), ""),
                 ("reading tickets", bash_event(f"grep -n T-1 {tracker}", self.elsewhere), ""),
                 ("a merge", bash_event("git merge topic", self.elsewhere), f"guard_merges {reading}"),
                 ("a push", bash_event("git push origin x", self.elsewhere), f"{reading} guard_tracker"),
                 ("a tracker write", bash_event(f"rm {tracker}", self.elsewhere), f"{reading} guard_tracker"),
                 ("a spawn", claude_spawn("No ticket line here.", self.elsewhere), "guard_repos guard_spawns"),
                 ("another tool", {"tool_name": "Read", "tool_input": {"file_path": "x"}, "cwd": self.elsewhere}, ""))
        for name, event, modules in cases:
            with self.subTest(name):
                r = subprocess.run([sys.executable, "-c", probe, GUARD, "--root", self.root], input=json.dumps(event),
                                   capture_output=True, text=True, timeout=30)
                self.assertEqual((r.stdout, r.stderr), ("", modules + "\n"))

    def test_a_bad_argument_never_blocks_and_the_guard_still_judges(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        for args in (("--tool",), ("--bogus", "x"), ("--root",), ("stray",)):
            with self.subTest(args=args):
                r = guard_process(self.root, json.dumps(claude_spawn("Ticket: T-1", self.elsewhere)), args=args)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertDenied(r.stdout, "T-1")
                self.assertIn("ignored", r.stderr)

    def test_the_tool_argument_of_installed_hook_commands_is_accepted_and_ignored(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        event = json.dumps(claude_spawn("Ticket: T-1", self.elsewhere))
        without = guard_process(self.root, event)
        self.assertDenied(without.stdout, "T-1")
        for tool in ("claude", "codex", "vim"):
            with self.subTest(tool=tool):
                r = guard_process(self.root, event, args=("--tool", tool))
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, without.stdout, ""))

    def test_other_tools_pass_silently(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        event = claude_spawn("", self.elsewhere, tool="Read")
        event["tool_input"] = {"file_path": "/x", "note": "Ticket: T-1"}
        self.assertAllowed(self.guard(event))

    # --- project resolution -------------------------------------------------------------------------------------

    def test_same_ticket_id_in_two_projects_is_resolved_from_the_working_directory(self):
        repo_a = os.path.join(self._tmp.name, "src", "a-repo")
        os.makedirs(os.path.join(repo_a, "backend"))
        self.write("local-paths.md", "# Local paths\n\n| Item | Local path |\n|---|---|\n"
                   f"| ws | `{self.root}` |\n| a | `{repo_a}` |\n"
                   f"| a data folder (NAS) | `{self.elsewhere}` |\n")
        self.project("a", self.ticket("T-1", "[status: ready]"))
        self.project("b", self.ticket("T-1", "[status: new]"))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", os.path.join(repo_a, "backend"))))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", os.path.join(self.root, "projects", "a"))))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", os.path.join(self.root, "projects", "b"))),
                          "T-1", "new")

    def test_a_linked_worktree_of_a_listed_repository_belongs_to_its_project(self):
        repo_a = os.path.join(self._tmp.name, "src", "a-repo")
        os.makedirs(repo_a)
        git(repo_a, "init", "-q", "-b", "main")
        git(repo_a, "commit", "-q", "--allow-empty", "-m", "init")
        tree = os.path.join(self._tmp.name, "trees", "a-wt")
        git(repo_a, "worktree", "add", "-q", "-b", "side", tree)
        os.makedirs(os.path.join(tree, "backend"))
        self.write("local-paths.md", f"| Item | Local path |\n|---|---|\n| a (main) | `{repo_a}` |\n")
        self.project("a", self.ticket("T-1", "[status: ready]"))
        self.project("b", self.ticket("T-1", "[status: new]"))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", os.path.join(tree, "backend"))))

    def test_a_linked_worktree_of_an_unlisted_repository_belongs_to_no_project(self):
        repo = os.path.join(self._tmp.name, "src", "unlisted")
        os.makedirs(repo)
        git(repo, "init", "-q", "-b", "main")
        git(repo, "commit", "-q", "--allow-empty", "-m", "init")
        tree = os.path.join(self._tmp.name, "trees", "u-wt")
        git(repo, "worktree", "add", "-q", "-b", "side", tree)
        self.write("local-paths.md", f"| Item | Local path |\n|---|---|\n| a | `{self.elsewhere}` |\n")
        self.project("a", self.ticket("T-1", "[status: ready]"))
        self.project("b", self.ticket("T-1", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", tree)), "T-1", "ambiguous")

    def test_same_ticket_id_in_two_projects_without_a_known_directory_is_refused_as_ambiguous(self):
        self.project("a", self.ticket("T-1", "[status: ready]"))
        self.project("b", self.ticket("T-1", "[status: ready]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "ambiguous")

    def test_project_ticket_prefix_names_the_project(self):
        self.project("a", self.ticket("T-1", "[status: ready]"))
        self.project("b", self.ticket("T-1", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: b T-1", self.elsewhere)), "T-1", "new")
        self.assertAllowed(self.guard(claude_spawn("Ticket: a T-1", self.elsewhere)))

    def test_named_project_without_that_ticket_is_refused_not_searched_globally(self):
        self.project("a", self.ticket("T-1", "[status: ready]"))
        self.project("b", self.ticket("T-2", "[status: ready]"))
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: b T-1", self.elsewhere)), "T-1", "no entry")
        self.assertIn("Ticket: <project> T-<n>", reason)

    def test_working_directory_project_without_that_ticket_is_refused_not_searched_globally(self):
        self.project("a", self.ticket("T-1", "[status: ready]"))
        self.project("b", self.ticket("T-2", "[status: ready]"))
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-1", os.path.join(self.root, "projects", "b"))),
                                   "T-1", "no entry")
        self.assertIn("Ticket: <project> T-<n>", reason)

    def test_task_tool_is_not_checked(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.elsewhere, tool="Task")))

    # --- Codex shape --------------------------------------------------------------------------------------------

    def test_codex_spawn_with_ticket_in_any_string_field_is_checked(self):
        self.project("p", self.ticket("T-1", "[status: new]"), self.ticket("T-2", "[status: ready]"))
        for tool_input in ({"message": "Ticket: T-1"}, {"items": [{"type": "text", "text": "a\nTicket: T-1"}]},
                           {"agent_type": "worker", "task": {"instructions": "Ticket: T-1"}}):
            self.assertDenied(self.guard(codex_spawn(tool_input, self.elsewhere)), "T-1")
        self.assertAllowed(self.guard(codex_spawn({"message": "Ticket: T-2"}, self.elsewhere)))
        self.assertAllowed(self.guard(codex_spawn({"message": "explore the code"}, self.elsewhere)))

    def test_codex_spawn_under_its_alias_agent_is_checked(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        event = codex_spawn({"message": "Ticket: T-1"}, self.elsewhere)
        event["tool_name"] = "Agent"
        self.assertDenied(self.guard(event), "T-1")

    # --- errors -------------------------------------------------------------------------------------------------

    def test_unreadable_input_is_reported_in_a_deny(self):
        self.assertDenied(self.guard(None, raw="not json"), "guard", "error")

    def test_internal_error_is_reported_in_a_deny(self):
        self.project("p", self.ticket("T-1", "[status: ready]"))
        os.chmod(os.path.join(self.root, "projects/p/TASKS.md"), 0)
        if os.access(os.path.join(self.root, "projects/p/TASKS.md"), os.R_OK):
            self.skipTest("running as a user who can read any file")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "guard", "error")

    def test_a_guard_whose_tasklib_cannot_be_imported_still_denies(self):
        alone = os.path.join(self._tmp.name, "alone")
        os.makedirs(alone)
        with open(GUARD, encoding="utf-8") as f:
            write_file(alone, "guard.py", f.read())   # no tasklib.py beside it
        r = subprocess.run([sys.executable, os.path.join(alone, "guard.py"), "--root", self.root], input="not json",
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        reason = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("guard", reason)
        self.assertIn("internal error", reason)


class TrackerCase(GuardCase):
    """A repository `ws` with a linked worktree `ws-slice` and its tracker folder `ws-tracker` (W-109)."""

    def setUp(self):
        super().setUp()
        self.project("p", self.ticket("T-1", "[status: ready]"),
                     self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        self.tree = os.path.join(self._tmp.name, "ws-slice")
        git(self.root, "worktree", "add", "-q", "-b", "slice", self.tree)
        self.tracker = add_tracker(self.root, os.path.join(self._tmp.name, "ws-tracker"))

    def in_tracker(self, *entries, spec=GRILLED):
        write_file(self.tracker, "projects/p/TASKS.md", tasks_text(*entries, spec=spec))


class TrackerFolderTest(TrackerCase):
    """W-109: a repository with a worktree on branch `tracker` keeps its ticket state there; every spawn is judged on
    the task files of that one folder, wherever the session runs. Ticket docs and specs stay in the checkout."""

    REVIEWED = "[status: reviewed docs/reviews/T-1_Review.md abc1234 2026-12-14]"

    def test_a_blocker_reviewed_only_in_the_tracker_lets_its_successor_spawn_from_every_checkout(self):  # T-89/T-90
        self.in_tracker(self.ticket("T-1", self.REVIEWED),
                        self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        for cwd in (self.root, self.tree, self.tracker, os.path.join(self.root, "projects/p"), self.elsewhere):
            with self.subTest(cwd=cwd):
                self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", cwd)))

    def test_a_blocker_set_to_reviewed_by_task_py_in_the_slice_lets_the_main_checkout_spawn(self):
        """W-117 scenario 1 (T-89/T-90) end to end: the slice session runs task.py; the main checkout's spawn passes."""
        self.in_tracker(self.ticket("T-1", "[status: ready]"),
                        self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        git(self.tracker, "add", "-A")
        git(self.tracker, "commit", "-q", "-m", "tickets")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.root)), "T-1")
        task = os.path.join(os.path.dirname(GUARD), "task.py")
        r = subprocess.run([sys.executable, task, "--root", self.tree, "status", "T-1", "reviewed",
                            "docs/reviews/T-1_Review.md", "abc1234", "2026-12-14"], capture_output=True, text=True,
                           timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.root)))

    def test_the_guard_of_a_linked_worktree_reads_the_tracker_too(self):
        self.in_tracker(self.ticket("T-1", self.REVIEWED),
                        self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        r = guard_process(self.tree, json.dumps(claude_spawn("Ticket: T-2", self.tree)))
        self.assertAllowed(r.stdout)

    def test_the_tracker_is_the_one_state_other_checkouts_copies_do_not_count(self):
        self.project("p", self.ticket("T-1", self.REVIEWED),
                     self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        write_file(self.tree, "projects/p/TASKS.md", "# Tasks\n\n## Open\n" + self.ticket("T-1", self.REVIEWED) + "\n")
        self.in_tracker(self.ticket("T-1", "[status: ready]"),
                        self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.root)), "T-2", "T-1")
        self.assertIn("ws-tracker", reason)

    def test_the_config_of_the_tracker_folder_wins_also_for_a_checkout_without_one(self):
        """W-117 (W-115 review P4, W-116 run): `tracker.toml` lies on `tracker`; a checkout's copy, or none, is not
        read."""
        os.remove(os.path.join(self.tree, "tracker.toml"))
        write_config(self.tracker, WORKSPACE_CONFIG.replace('name = "ws"', 'name = "tracked"'))
        self.in_tracker(self.ticket("T-1", "[status: new]"))
        for checkout in (self.tree, self.root):
            with self.subTest(checkout=checkout):
                r = guard_process(checkout, json.dumps(claude_spawn("Ticket: T-1", checkout)))
                reason = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
                self.assertTrue(reason.startswith("tracked guard"), reason)
                self.assertIn("'new'", reason)

    def test_a_ticket_missing_from_the_tracker_has_no_entry(self):
        self.in_tracker(self.ticket("T-1", "[status: ready]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.root)), "T-2", "no entry")

    def test_a_blocker_in_the_trackers_done_history_counts_as_finished(self):
        self.in_tracker(self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        write_file(self.tracker, "projects/p/TASKS_Done.md", "# Done\n\n- [x] T-1 Old — done 2026-12-14 — ok\n")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.root)))

    def test_the_spec_entry_is_read_in_the_tracker_not_in_the_checkout(self):
        self.project("p", self.ticket("T-1", "[status: ready]"))
        self.in_tracker(self.ticket("T-1", "[status: ready]"), spec="[spec: new]")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.root)), "T-1", "not grilled")
        self.in_tracker(self.ticket("T-1", "[status: ready]"))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.root)))

    def test_a_tracker_on_the_main_checkout_is_found_from_a_linked_worktree(self):
        repo = os.path.join(self._tmp.name, "repo")
        write_config(repo)
        write_file(repo, "projects/p/TASKS.md", "# Tasks\n")
        git(repo, "init", "-q", "-b", "main")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "init")
        tree = os.path.join(self._tmp.name, "repo-side")
        git(repo, "worktree", "add", "-q", "-b", "side", tree)
        git(repo, "checkout", "-q", "--orphan", "tracker")
        write_file(repo, "projects/p/TASKS.md", "# Tasks\n\n## Open\n" + self.ticket("T-5", "[status: new]") + "\n")
        r = guard_process(tree, json.dumps(claude_spawn("Ticket: T-5", tree)))
        reason = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("'new'", reason)

    def test_a_tracker_folder_that_was_removed_is_skipped(self):
        self.in_tracker(self.ticket("T-1", "[status: new]"))
        shutil.rmtree(self.tracker)
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.root)))

    def test_the_merge_guard_reads_the_markers_in_the_tracker(self):
        self.project("p", self.ticket("T-1", "[status: merged abc1234 slice 2026-12-14]"))
        self.in_tracker(self.ticket("T-1", "[status: reviewed docs/r.md abc1234 2026-12-14]"))
        self.assertAllowed(self.guard(bash_event("git merge main", self.tree)))
        self.in_tracker(self.ticket("T-1", "[status: merged abc1234 slice 2026-12-14]"))
        self.project("p", self.ticket("T-1", "[status: ready]"))
        self.assertDenied(self.guard(bash_event("git merge main", self.tree)), "T-1", "slice", "ws-tracker")

    def test_a_spawn_starts_no_git(self):
        self.in_tracker(self.ticket("T-1", self.REVIEWED),
                        self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        bin_dir = os.path.join(self._tmp.name, "bin")
        log = os.path.join(self._tmp.name, "git.log")
        write_file(bin_dir, "git", f'#!/bin/sh\necho "$@" >> "{log}"\nexit 1\n')
        os.chmod(os.path.join(bin_dir, "git"), 0o755)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        env["PATH"] = bin_dir + os.pathsep + env["PATH"]
        for prompt, cwd in (("Ticket: T-2", self.tree), ("Ticket: T-1", self.root)):
            r = subprocess.run([sys.executable, GUARD, "--root", self.root], capture_output=True, text=True,
                               input=json.dumps(claude_spawn(prompt, cwd)), env=env, timeout=30)
            self.assertEqual(r.stdout, "", r.stdout)
        self.assertFalse(os.path.exists(log), "a spawn check started git")


class SpecEntryTest(TrackerCase):
    """W-112: a ticket names its spec entry (`Spec: <ID>`); the gate reads that entry's `[spec: …]` marker, never a
    document, so it holds wherever the spec file lies (or none at all)."""

    SPEC_GRILLED = "[spec: grilled (docs/G.md, Andreas 2026-12-14)]"

    def spec_ticket(self, tid, spec_id):
        return f"- [ ] {tid} Ticket [status: ready] (`docs/t/{tid}.md`)\n  Spec: {spec_id}"

    def test_a_ready_ticket_whose_spec_entry_is_grilled_passes_with_no_spec_file_anywhere(self):
        self.in_tracker(f"- [ ] T-9 The spec {self.SPEC_GRILLED} (`docs/S.md`)", self.spec_ticket("T-1", "T-9"))
        for cwd in (self.root, self.tree, self.elsewhere):
            with self.subTest(cwd=cwd):
                self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", cwd)))

    def test_a_ready_ticket_whose_spec_entry_is_new_is_refused_though_the_spec_file_says_grilled(self):
        self.in_tracker("- [ ] T-9 The spec [spec: new] (`docs/S.md`)", self.spec_ticket("T-1", "T-9"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.root)), "T-1", "T-9", "new")

    def test_the_documents_of_an_entry_naming_its_spec_entry_are_never_opened(self):
        """The ticket doc names an ungrilled spec file; the spec entry alone decides."""
        self.write("projects/p/docs/t/T-1.md", "# T-1\n\nSpec: `docs/Draft.md`.\n")
        self.write("projects/p/docs/Draft.md", "# Draft\n\nStatus: draft\n")
        self.in_tracker(f"- [ ] T-9 The spec {self.SPEC_GRILLED}", self.spec_ticket("T-1", "T-9"))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.root)))

    def test_a_missing_spec_entry_or_one_without_a_spec_marker_is_refused(self):
        self.in_tracker("- [ ] T-8 Plain task", self.spec_ticket("T-1", "T-7"), self.spec_ticket("T-2", "T-8"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.root)), "T-1", "T-7", "not found")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.root)), "T-2", "T-8", "[spec:")

    def test_a_ticket_naming_no_spec_entry_is_refused_though_its_ticket_doc_names_a_grilled_spec(self):
        """W-117: the document-reading gate is gone; only `Spec: <ID>` names a ticket's spec."""
        self.write("projects/p/docs/t/T-1.md", "# T-1\n\nSpec: `docs/G.md`.\n")
        self.write("projects/p/docs/G.md", "# Spec\n\n" + GRILLED)
        self.in_tracker("- [ ] T-1 Ticket [status: ready] (spec `docs/G.md`) (`docs/t/T-1.md`)")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.root)), "T-1", "Spec: <ID>")

    def test_a_spec_entry_in_the_done_history_counts(self):
        self.in_tracker(self.spec_ticket("T-1", "T-9"))
        write_file(self.tracker, "projects/p/TASKS_Done.md",
                   f"# Done\n\n- [x] T-9 The spec {self.SPEC_GRILLED} — done 2026-12-14 — ok\n")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.root)))


def bash_event(command, cwd, shape="claude"):
    """PreToolUse input of the shell tool: Claude Code and Codex both name it Bash with tool_input.command."""
    base = {"session_id": "s1", "cwd": cwd, "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "tool_input": {"command": command}}
    if shape == "codex":
        base.update({"transcript_path": None, "model": "gpt-5", "turn_id": "t1", "tool_use_id": "c1"})
    else:
        base.update({"transcript_path": "/tmp/t.jsonl", "permission_mode": "default"})
    return base


class MergeGuardTest(GuardCase):
    """Merge check: a fixture repository on a known branch plus tickets merged into branches."""

    def setUp(self):
        super().setUp()
        self.repo = os.path.join(self._tmp.name, "repo")
        os.makedirs(self.repo)
        git(self.repo, "init", "-q", "-b", "feature/x")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "init")
        self.other = os.path.join(self._tmp.name, "other")
        os.makedirs(self.other)
        git(self.other, "init", "-q", "-b", "dev")
        git(self.other, "commit", "-q", "--allow-empty", "-m", "init")

    def merged(self, tid, branch="feature/x", state="merged"):
        ev = f"merged abc1234 {branch} 2026-12-01" if state == "merged" else "reviewed docs/r.md abc1234 2026-12-01"
        return self.ticket(tid, f"[status: {ev}]")

    def test_merge_is_refused_while_a_ticket_merged_on_the_branch_is_not_reviewed(self):
        self.project("p", self.merged("T-1"))
        reason = self.assertDenied(self.guard(bash_event("git merge origin/dev", self.repo)), "T-1", "feature/x",
                                   "reviewed")
        self.assertIn("projects/p/TASKS.md", reason)

    def test_codex_shape_is_refused_too(self):
        self.project("p", self.merged("T-1"))
        self.assertDenied(self.guard(bash_event("git merge topic", self.repo, "codex")), "T-1")

    def test_merge_passes_when_the_ticket_is_reviewed_or_merged_on_another_branch(self):
        self.project("p", self.merged("T-1", state="reviewed"), self.merged("T-2", branch="dev"))
        self.assertAllowed(self.guard(bash_event("git merge topic", self.repo)))

    def test_any_project_and_the_root_tasks_file_count(self):
        self.write("TASKS.md", "# Tasks\n\n## Open\n" + self.merged("W-9") + "\n")
        self.assertDenied(self.guard(bash_event("git merge topic", self.repo)), "W-9")

    def test_merging_the_integration_branch_into_dev_is_covered(self):
        self.project("p", self.merged("T-1", branch="dev"))
        self.assertDenied(self.guard(bash_event("git merge feature/x", self.other)), "T-1", "dev")

    def test_other_commands_pass_silently(self):
        self.project("p", self.merged("T-1"))
        for cmd in ("git status", "git commit -m 'merge notes'", "ls merge", "echo merged", "git log --merges",
                    "git merge-base a b", "git mergetool", "git merge --abort", "git merge --quit",
                    "git merge --continue"):
            self.assertAllowed(self.guard(bash_event(cmd, self.repo)))

    def test_merge_is_found_in_compound_commands_and_with_git_options(self):
        self.project("p", self.merged("T-1"))
        for cmd in ("cd . && git merge topic", "git fetch; git merge topic", "git -c a=b merge topic",
                    "echo hi | git merge topic", "true || git merge --no-ff topic", "FOO=1 git merge topic",
                    "git fetch\ngit merge topic"):
            self.assertDenied(self.guard(bash_event(cmd, self.repo)), "T-1")

    def test_merge_is_found_behind_shell_keywords_comments_and_groups(self):  # W-108 whole review
        self.project("p", self.merged("T-1"))
        for cmd in ("for b in a c; do git merge --no-ff topic; done", "if git merge topic; then echo; fi",
                    "# Andreas's merge\ngit merge topic", f"(cd {self.other} && git status); git merge topic",
                    "bash <<'E'\ngit merge topic\nE", "echo 'a << b'\ngit merge topic"):
            with self.subTest(cmd=cmd):
                self.assertDenied(self.guard(bash_event(cmd, self.repo)), "T-1")
        for cmd in ("cat > notes.md <<'E'\ngit merge topic\nE", "git commit -F - <<'E'\ngit merge topic\nE",
                    "git status # git merge topic"):
            with self.subTest(cmd=cmd):
                self.assertAllowed(self.guard(bash_event(cmd, self.repo)))

    def test_git_dash_c_directory_decides_the_branch(self):
        self.project("p", self.merged("T-1"))
        self.assertDenied(self.guard(bash_event(f"git -C {self.repo} merge topic", self.other)), "T-1")
        self.assertAllowed(self.guard(bash_event(f"git -C {self.other} merge topic", self.repo)))

    def test_cd_before_the_merge_decides_the_branch(self):
        self.project("p", self.merged("T-1"))
        self.assertDenied(self.guard(bash_event(f"cd {self.repo} && git merge topic", self.other)), "T-1")
        self.assertAllowed(self.guard(bash_event(f"cd {self.other} && git merge topic", self.repo)))

    def test_merge_outside_a_repository_or_on_a_detached_head_passes(self):
        self.project("p", self.merged("T-1"))
        self.assertAllowed(self.guard(bash_event("git merge topic", self.elsewhere)))
        git(self.repo, "checkout", "-q", "--detach")
        self.assertAllowed(self.guard(bash_event("git merge topic", self.repo)))

    def test_unparsable_merge_command_is_still_checked_on_the_cwd_branch(self):
        self.project("p", self.merged("T-1"))
        self.assertDenied(self.guard(bash_event("git merge 'topic", self.repo)), "T-1")

    # --- review fixes ----------------------------------------------------------------------------------------------

    SHAPES = ("claude", "codex")

    def assertDeniedInBothShapes(self, command, cwd, *words):
        for shape in self.SHAPES:
            with self.subTest(command=command, shape=shape):
                self.assertDenied(self.guard(bash_event(command, cwd, shape)), *words)

    def assertAllowedInBothShapes(self, command, cwd):
        for shape in self.SHAPES:
            with self.subTest(command=command, shape=shape):
                self.assertAllowed(self.guard(bash_event(command, cwd, shape)))

    def test_merge_in_an_unresolvable_directory_is_refused_with_a_reason(self):
        self.project("p", self.merged("T-1"))
        for cmd in ('cd "$REPO" && git merge x', 'git -C "$DIR" merge x', "cd - && git merge x",
                    "cd $(pwd)/sub && git merge x"):
            self.assertDeniedInBothShapes(cmd, self.repo, "directory", "from the repository directory")

    def test_a_known_directory_after_an_unresolvable_one_is_resolved_again(self):
        self.project("p", self.merged("T-1"))
        self.assertAllowedInBothShapes(f'cd "$X" && cd {self.other} && git merge topic', self.repo)

    def test_wrapped_merges_are_found(self):
        self.project("p", self.merged("T-1"))
        for cmd in ('bash -c "git merge t"', "sh -c 'git fetch; git merge t'", "(git merge t)", "{ git merge t; }",
                    "/usr/bin/git merge t", "env GIT_X=1 git merge t", "time git merge t", "command git merge t",
                    "echo t | xargs git merge", "bash -lc 'cd . && git merge t'", "nice -n 5 git merge t"):
            self.assertDeniedInBothShapes(cmd, self.repo, "T-1")

    def test_wrapped_commands_that_do_not_merge_pass(self):
        self.project("p", self.merged("T-1"))
        for cmd in ('bash -c "git status"', "(git log)", "env git status", "git commit -m 'git merge x'",
                    'echo "git merge x"'):
            self.assertAllowedInBothShapes(cmd, self.repo)

    def test_a_broken_input_on_the_shell_tool_passes_with_a_note_on_stderr(self):
        raw = '{"tool_name": "Bash", "cwd": "/x", "tool_input": {"command": "ls'
        r = subprocess.run([sys.executable, GUARD, "--root", self.root], input=raw, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertIn("guard", r.stderr)

    def test_a_merge_with_an_internal_error_is_refused(self):
        self.project("p", self.merged("T-1"))
        os.chmod(os.path.join(self.root, "projects/p/TASKS.md"), 0)
        if os.access(os.path.join(self.root, "projects/p/TASKS.md"), os.R_OK):
            self.skipTest("running as a user who can read any file")
        self.assertDeniedInBothShapes("git merge topic", self.repo, "guard", "error")
        self.assertAllowedInBothShapes("ls -l", self.repo)

    def test_help_does_not_merge(self):
        self.project("p", self.merged("T-1"))
        for cmd in ("git merge --help", "git merge -h", "git merge -h topic"):
            self.assertAllowedInBothShapes(cmd, self.repo)

    def test_switching_the_branch_earlier_in_the_command_decides_the_branch(self):
        git(self.repo, "branch", "dev")
        self.project("p", self.merged("T-1", branch="dev"))
        self.assertAllowedInBothShapes("git merge topic", self.repo)  # on feature/x: nothing merged there
        for cmd in ("git switch dev && git merge topic", "git checkout dev; git merge topic",
                    "git switch -c dev2 && git switch dev && git merge topic"):
            self.assertDeniedInBothShapes(cmd, self.repo, "T-1", "dev")
        self.assertAllowedInBothShapes("git checkout somefile && git merge topic", self.repo)
        self.assertAllowedInBothShapes("git switch --detach && git merge topic", self.repo)

    def test_switching_to_an_unknown_branch_is_refused(self):
        self.project("p", self.merged("T-1", branch="dev"))
        for cmd in ("git switch - && git merge topic", 'git checkout "$B" && git merge topic'):
            self.assertDeniedInBothShapes(cmd, self.repo, "branch", "from the repository directory")

    def test_abort_only_counts_as_an_option_of_the_merge_itself(self):
        self.project("p", self.merged("T-1"))
        self.assertDeniedInBothShapes("git merge -m --abort topic", self.repo, "T-1")
        self.assertDeniedInBothShapes("git merge topic; echo --abort", self.repo, "T-1")
        self.assertAllowedInBothShapes("git merge --no-ff --abort", self.repo)

    def test_merging_a_branch_with_an_unreviewed_ticket_is_refused_whatever_the_current_branch(self):
        self.project("p", self.merged("T-1", branch="w-47"))
        for cmd in ("git merge w-47", "git merge --no-ff -m 'msg' origin/w-47", "git fetch && git merge origin/w-47"):
            self.assertDeniedInBothShapes(cmd, self.other, "T-1", "w-47")
        self.assertAllowedInBothShapes("git merge w-48", self.other)
        self.assertAllowedInBothShapes("git merge -m w-47 topic", self.other)  # w-47 is the message here

    # --- coverage: reviewed or accepted ticket work comes in only with commits a review covered -------------------

    def commit(self, branch, message):
        """A new empty commit `message` on `branch` of self.repo, created from the current HEAD when missing; the
        current branch is restored. Returns the commit's full hash."""
        repo = self.repo
        back = git(repo, "symbolic-ref", "--short", "HEAD").stdout.strip()
        if git(repo, "show-ref", "--verify", "-q", "refs/heads/" + branch, check=False).returncode:
            git(repo, "branch", branch)
        git(repo, "switch", "-q", branch)
        git(repo, "commit", "-q", "--allow-empty", "-m", message)
        sha = git(repo, "rev-parse", "HEAD").stdout.strip()
        git(repo, "switch", "-q", back)
        return sha

    def marked(self, tid, commit, word="reviewed"):
        """`tid` with a `reviewed` (or `accepted`) marker on `commit` (shortened as people write it)."""
        evidence = "docs/r.md" if word == "reviewed" else "Andreas"
        ev = f"{word} {evidence} {commit[:10]} 2026-12-09"
        return self.ticket(tid, f"[status: {ev}]")

    def test_a_late_commit_of_a_reviewed_ticket_is_refused_naming_it_and_the_ticket(self):
        reviewed = self.commit("topic", "T-1: Work")
        extra = self.commit("topic", "T-1: Unreviewed fix")
        self.project("p", self.marked("T-1", reviewed))
        self.assertDeniedInBothShapes("git merge topic", self.repo, "T-1", extra[:7], "Unreviewed fix")

    def test_a_late_commit_is_refused_although_a_later_tickets_review_sits_on_top(self):
        first = self.commit("w-1", "T-1: Work")
        late = self.commit("w-1", "T-1: Late fix after the review")
        later = self.commit("w-1", "T-2: Work merged into the integration branch")
        self.project("p", self.marked("T-1", first), self.marked("T-2", later))
        reason = self.assertDenied(self.guard(bash_event("git merge w-1", self.repo)), "T-1", late[:7],
                                   "Late fix after the review")
        self.assertNotIn(later[:7], reason)

    def test_a_merge_whose_tip_is_the_reviewed_commit_passes(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.project("p", self.marked("T-1", reviewed))
        self.assertAllowedInBothShapes("git merge topic", self.repo)
        self.assertAllowedInBothShapes("git merge --no-ff -m 'T-1' topic", self.repo)

    def test_an_integration_branch_with_two_reviewed_tickets_each_covered_passes(self):
        first = self.commit("w-1", "T-1: Work")
        later = self.commit("w-1", "T-2: Work merged into the integration branch")
        self.project("p", self.marked("T-1", first), self.marked("T-2", later))
        git(self.other, "switch", "-q", "-c", "unrelated")  # the second repository plays no part
        self.assertAllowedInBothShapes("git merge w-1", self.repo)

    def test_plain_commits_mixed_with_covered_ticket_work_pass(self):
        self.commit("dev", "Plain refactor")
        reviewed = self.commit("dev", "T-1: Work")
        self.commit("dev", "Update the README")
        self.commit("dev", "fix: T-1: mentioned, not named first")
        self.project("p", self.marked("T-1", reviewed))
        self.assertAllowedInBothShapes("git merge dev", self.repo)

    def test_a_ticket_branch_merged_straight_into_dev_with_a_late_commit_is_refused(self):
        git(self.repo, "branch", "dev")
        accepted = self.commit("t-1", "T-1: Work")
        extra = self.commit("t-1", "T-1: Late change")
        self.project("p", self.marked("T-1", accepted, word="accepted"))
        reason = self.assertDenied(self.guard(bash_event("git switch dev && git merge --no-ff t-1", self.repo)),
                                   "T-1", "accepted", extra[:7], "Late change", "/code-review",
                                   "[status: accepted Andreas <commit> <date>]")
        self.assertIn("no override", reason)
        self.assertNotIn("[status: reviewed", reason)

    def test_a_commit_naming_a_ticket_without_a_commit_carrying_marker_passes(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.commit("topic", "T-2: Work of a ready ticket")
        self.commit("topic", "T-3: Work of a merged ticket")
        self.commit("topic", "T-9: Work of a ticket without an entry")
        self.project("p", self.marked("T-1", reviewed), self.ticket("T-2", "[status: ready]"),
                     self.merged("T-3", branch="elsewhere"))
        self.assertAllowedInBothShapes("git merge topic", self.repo)

    def test_merge_commits_are_skipped(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.commit("side", "Plain side work")
        git(self.repo, "switch", "-q", "topic")
        git(self.repo, "merge", "-q", "--no-ff", "-m", "T-1: Merge side", "side")
        git(self.repo, "switch", "-q", "feature/x")
        self.project("p", self.marked("T-1", reviewed))
        self.assertAllowedInBothShapes("git merge topic", self.repo)

    def test_the_ticket_a_subject_names_is_resolved_like_a_ticket_line(self):
        reviewed = self.commit("topic", "p T-1: Work")
        self.commit("topic", "q T-1: Work of the other project's ticket")
        self.project("p", self.marked("T-1", reviewed))
        self.project("q", self.ticket("T-1", "[status: ready]"))
        self.assertAllowedInBothShapes("git merge topic", self.repo)
        extra = self.commit("topic", "p T-1: Late fix")
        self.assertDeniedInBothShapes("git merge topic", self.repo, "T-1", extra[:7], "projects/p/TASKS.md")

    def test_a_workspace_ticket_named_in_a_subject_is_covered_too(self):
        reviewed = self.commit("topic", "workspace W-2: Work")
        extra = self.commit("topic", "workspace W-2: Late fix")
        self.write("TASKS.md", "# Tasks\n\n## Open\n" + self.marked("W-2", reviewed) + "\n")
        self.assertDeniedInBothShapes("git merge topic", self.repo, "W-2", extra[:7])

    def test_a_subject_naming_a_ticket_found_in_two_projects_is_refused_as_ambiguous(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.project("p", self.marked("T-1", reviewed))
        self.project("q", self.marked("T-1", reviewed))
        reason = self.assertDenied(self.guard(bash_event("git merge topic", self.repo)),
                                   "T-1: Work` names T-1, which is ambiguous: projects/p/TASKS.md:5, "
                                   "projects/q/TASKS.md:5.", "project's directory")
        self.assertNotIn("names T-1 is ambiguous", reason)
        self.assertDeniedInBothShapes("git merge topic", self.repo, "which is ambiguous")

    def test_a_subject_naming_a_ticket_found_twice_without_a_commit_carrying_marker_passes(self):
        self.commit("topic", "T-1: Work")
        reviewed = self.commit("topic", "T-2: Work")
        self.project("p", self.ticket("T-1", "[status: ready]"), self.marked("T-2", reviewed))
        self.project("q", self.merged("T-1", branch="elsewhere"))
        self.assertAllowedInBothShapes("git merge topic", self.repo)

    def test_a_ticket_judged_through_another_repositorys_config_is_covered_too(self):
        reviewed = self.commit("topic", "q T-1: Work")
        extra = self.commit("topic", "q T-1: Late fix")
        write_config(self.other, OWN_CONFIG)
        write_file(self.other, "TASKS.md", "# Tasks\n\n## Open\n" + self.marked("T-1", reviewed) + "\n")
        self.write("local-paths.md", f"| Item | Path |\n|---|---|\n| q (main) | `{self.other}` |\n")
        self.assertDeniedInBothShapes("git merge topic", self.repo, "T-1", extra[:7], "Late fix")

    def test_a_merge_that_brings_in_no_ticket_work_passes(self):
        reviewed = self.commit("w-1", "T-1: Work")
        git(self.repo, "merge", "-q", "w-1")  # T-1's work is already on feature/x
        self.commit("plain", "plain task work")
        self.project("p", self.marked("T-1", reviewed))
        self.assertAllowedInBothShapes("git merge plain", self.repo)
        self.assertAllowedInBothShapes("git merge w-1", self.repo)

    def test_a_marker_commit_unknown_to_the_repository_leaves_its_ticket_out_of_scope(self):
        self.commit("topic", "T-1: Work")
        reviewed = self.commit("topic", "T-2: Work")
        self.commit("topic", "T-1: More work of a ticket reviewed in another repository")
        self.project("p", self.marked("T-1", "1234567abc"), self.marked("T-2", reviewed))
        self.assertAllowedInBothShapes("git merge topic", self.repo)

    def test_a_merge_with_a_diverged_target_is_judged_against_the_target(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.commit("feature/x", "work on the target since")
        git(self.repo, "reset", "-q", "--hard", "feature/x")
        self.project("p", self.marked("T-1", reviewed))
        self.assertAllowedInBothShapes("git merge --no-ff topic", self.repo)
        extra = self.commit("topic", "T-1: Unreviewed fix")
        self.assertDeniedInBothShapes("git merge --no-ff topic", self.repo, "T-1", extra[:7])
        self.assertDeniedInBothShapes(f"git -C {self.repo} merge origin/none topic", self.other, "T-1", extra[:7])

    def test_coverage_is_judged_on_the_branch_switched_to_and_for_each_source(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.commit("topic", "T-1: Unreviewed fix")
        git(self.repo, "branch", "dev", "topic")  # dev already holds everything of topic
        self.project("p", self.marked("T-1", reviewed))
        self.assertAllowedInBothShapes("git switch dev && git merge topic", self.repo)
        self.assertDeniedInBothShapes("git merge plain-missing topic", self.repo, "T-1", "T-1: Unreviewed fix")

    def test_merged_and_not_reviewed_is_still_refused_beside_covered_work(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.project("p", self.marked("T-1", reviewed), self.merged("T-2", branch="topic"))
        self.assertDeniedInBothShapes("git merge topic", self.repo, "T-2", "not reviewed")

    def test_a_fast_forward_merge_with_uncovered_commits_is_refused(self):
        reviewed = self.commit("topic", "T-1: Work")
        extra = self.commit("topic", "T-1: Unreviewed fix")
        self.project("p", self.marked("T-1", reviewed))
        self.assertDeniedInBothShapes("git merge --ff-only topic", self.repo, "T-1", extra[:7], "T-1: Unreviewed fix")

    def test_a_branch_created_in_the_command_is_judged_from_the_commit_it_starts_from(self):
        reviewed = self.commit("topic", "T-1: Work")
        extra = self.commit("topic", "T-1: Unreviewed fix")
        self.project("p", self.marked("T-1", reviewed))
        for cmd in ("git switch -c new topic && git merge topic", "git checkout -b new topic && git merge topic",
                    "git switch topic && git switch -c new && git merge topic"):
            self.assertAllowedInBothShapes(cmd, self.repo)
        for cmd in ("git switch -c new && git merge topic", "git checkout -b new && git merge topic",
                    "git switch topic && git checkout -b new feature/x && git merge topic"):
            self.assertDeniedInBothShapes(cmd, self.repo, "T-1", extra[:7])

    def test_a_merge_into_a_commit_the_guard_cannot_work_out_is_refused(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.commit("topic", "T-1: Unreviewed fix")
        self.project("p", self.marked("T-1", reviewed))
        for cmd in ("git switch --detach && git merge topic", 'git switch -c new "$X" && git merge topic',
                    "git switch --orphan new && git merge topic",
                    "git switch topic && git switch -c new - && git merge topic"):
            self.assertDeniedInBothShapes(cmd, self.repo, "cannot work out", "in a command of its own")

    def test_a_merge_without_a_source_judges_the_upstream_of_the_branch(self):
        reviewed = self.commit("topic", "T-1: Work")
        extra = self.commit("topic", "T-1: Unreviewed fix")
        self.project("p", self.marked("T-1", reviewed))
        git(self.repo, "branch", "--set-upstream-to=topic")
        self.assertDeniedInBothShapes("git merge", self.repo, "T-1", extra[:7])
        self.assertDeniedInBothShapes("git merge --no-edit", self.repo, "T-1", extra[:7])
        git(self.repo, "branch", "--unset-upstream")
        self.assertAllowedInBothShapes("git merge", self.repo)

    def test_a_failing_git_call_in_the_coverage_check_refuses_the_merge(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.commit("topic", "T-1: Unreviewed fix")
        self.project("p", self.marked("T-1", reviewed))
        real = subprocess.run(["sh", "-c", "command -v git"], capture_output=True, text=True).stdout.strip()
        for failing in ("rev-list", "log"):
            with self.subTest(failing=failing):
                bin_dir = os.path.join(self._tmp.name, "bin-" + failing)
                write_file(bin_dir, "git", f'#!/bin/sh\ncase " $* " in *" {failing} "*) echo "boom" >&2; exit 128;; '
                                           f'esac\nexec "{real}" "$@"\n')
                os.chmod(os.path.join(bin_dir, "git"), 0o755)
                env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
                env["PATH"] = bin_dir + os.pathsep + env["PATH"]
                r = subprocess.run([sys.executable, GUARD, "--root", self.root], capture_output=True, text=True,
                                   input=json.dumps(bash_event("git merge topic", self.repo)), env=env, timeout=30)
                self.assertDenied(r.stdout, f"`git {failing}`", "boom")

    def test_shell_commands_that_do_not_merge_start_no_git(self):
        reviewed = self.commit("topic", "T-1: Work")
        self.commit("topic", "T-1: Unreviewed fix")
        self.project("p", self.marked("T-1", reviewed))
        bin_dir = os.path.join(self._tmp.name, "bin")
        log = os.path.join(self._tmp.name, "git.log")
        real = subprocess.run(["sh", "-c", "command -v git"], capture_output=True, text=True).stdout.strip()
        write_file(bin_dir, "git", f'#!/bin/sh\necho "$@" >> "{log}"\nexec "{real}" "$@"\n')
        os.chmod(os.path.join(bin_dir, "git"), 0o755)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        env["PATH"] = bin_dir + os.pathsep + env["PATH"]

        def run(command):
            r = subprocess.run([sys.executable, GUARD, "--root", self.root], capture_output=True, text=True,
                               input=json.dumps(bash_event(command, self.repo)), env=env, timeout=30)
            return r.stdout

        for cmd in ("git status", "ls -l", "git log --oneline", "git commit -m 'merge notes'", "git merge-base a b"):
            self.assertEqual(run(cmd), "")
        self.assertFalse(os.path.exists(log), "a command that does not merge started git")
        self.assertIn("T-1", run("git merge topic"))  # the wrapper itself works
        self.assertTrue(os.path.exists(log))

    # --- another repository with its own config: judged with that config, whatever guards run there (W-125) ---------

    def own_repository(self, repo, *entries):
        """`repo` with a config of its own (name `own`, decider Thomas, one TASKS.md of T- IDs) and these entries."""
        write_config(repo, OWN_CONFIG)
        write_file(repo, "TASKS.md", "# Tasks\n\n## Open\n" + "".join(e + "\n" for e in entries))

    def test_spawn_in_a_repository_with_its_own_config_is_judged_with_it(self):
        self.project("p", self.ticket("T-1", "[status: ready]"))  # the guard's own entry does not count there
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"))
        os.makedirs(os.path.join(self.repo, "src"))
        for cwd in (self.repo, os.path.join(self.repo, "src")):
            reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-1", cwd)), "T-1", "new", "Thomas")
            self.assertTrue(reason.startswith("own guard ("), reason)
            self.assertNotIn("Andreas", reason)

    def test_merge_in_a_repository_with_its_own_config_is_judged_with_it_also_via_cd_and_git_c(self):
        self.project("p", self.merged("T-1"))  # the guard's own repository: not what judges here
        self.own_repository(self.repo, self.merged("T-7"))
        for cmd, cwd in (("git merge topic", self.repo), (f"cd {self.repo} && git merge topic", self.elsewhere),
                         (f"git -C {self.repo} merge topic", self.elsewhere)):
            reason = self.assertDenied(self.guard(bash_event(cmd, cwd)), "T-7", "Thomas")
            self.assertTrue(reason.startswith("own guard ("), reason)
            self.assertNotIn("T-1", reason)

    def test_a_merge_the_own_config_allows_passes(self):
        self.project("p", self.merged("T-1"))
        self.own_repository(self.repo)
        self.assertAllowed(self.guard(bash_event("git merge topic", self.repo)))

    def test_a_linked_worktree_of_a_repository_with_its_own_config_is_judged_with_it(self):
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"), self.merged("T-7", branch="side"))
        git(self.repo, "add", "TASKS.md", "tracker.toml")
        git(self.repo, "commit", "-q", "-m", "tracker")
        tree = os.path.join(self._tmp.name, "repo-tree")
        git(self.repo, "worktree", "add", "-q", "-b", "side", tree)
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", tree)), "T-1", "Thomas")
        self.assertDenied(self.guard(bash_event("git merge topic", tree)), "T-7", "Thomas")

    def test_a_named_project_ticket_is_judged_with_the_config_of_its_source_repository(self):
        self.write("local-paths.md", f"| Item | Path |\n|---|---|\n| p (main) | `{self.repo}` |\n")
        self.project("p", self.ticket("T-1", "[status: ready]"))  # the workspace's own entry does not count here
        self.project("q", self.ticket("T-2", "[status: new]"))
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"))
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: p T-1\nTicket: q T-2", self.root)),
                                   "T-1", "T-2", "Thomas", "Andreas")
        self.assertIn("own guard (", reason)
        self.assertIn("ws guard (", reason)

    def multi_repository(self, repo, **projects):
        """`repo` with a config of its own (name `multi`, decider Thomas, `projects/*/TASKS.md` of T- IDs) and these
        entries per project."""
        write_config(repo, 'name = "multi"\ndeciders = ["Thomas"]\n\n[[tasks]]\npath = "projects/*/TASKS.md"\n'
                     'prefix = "T-"\n')
        for name, entries in projects.items():
            base = f"projects/{name}"
            write_file(repo, f"{base}/TASKS.md", tasks_text(*entries, spec=GRILLED.replace("Andreas", "Thomas")))

    def test_tickets_in_another_repository_are_looked_up_in_the_project_of_the_cwd_or_the_named_one(self):
        self.multi_repository(self.repo, a=[self.ticket("T-1", "[status: ready]")],
                              b=[self.ticket("T-1", "[status: new]")])
        in_a, in_b = os.path.join(self.repo, "projects", "a"), os.path.join(self.repo, "projects", "b")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", in_a)))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", in_b)), "T-1", "new", "Thomas")
        self.assertAllowed(self.guard(claude_spawn("Ticket: a T-1", in_b)))
        self.assertDenied(self.guard(claude_spawn("Ticket: b T-1", self.repo)), "T-1", "new", "Thomas")

    def test_a_named_project_ticket_judged_in_its_source_repository_is_looked_up_in_that_project(self):
        self.write("local-paths.md", f"| Item | Path |\n|---|---|\n| a (main) | `{self.repo}` |\n")
        self.project("a")
        self.multi_repository(self.repo, a=[self.ticket("T-1", "[status: ready]")],
                              b=[self.ticket("T-1", "[status: new]")])
        self.assertAllowed(self.guard(claude_spawn("Ticket: a T-1", self.root)))

    def test_of_two_source_repositories_the_one_with_a_config_judges_whatever_the_order(self):
        self.own_repository(self.other, self.ticket("T-1", "[status: new]"))  # self.repo has no config
        self.project("p")
        rows = [f"| p (main) | `{self.repo}` |", f"| p (source) | `{self.other}` |"]
        for order in (rows, rows[::-1]):
            with self.subTest(first=order[0]):
                self.write("local-paths.md", "| Item | Path |\n|---|---|\n" + "\n".join(order) + "\n")
                self.assertDenied(self.guard(claude_spawn("Ticket: p T-1", self.root)), "T-1", "new", "Thomas")

    def test_refusals_of_two_repositories_carry_each_name(self):
        self.project("p", self.merged("T-1", branch="dev"))
        self.own_repository(self.repo, self.merged("T-7"))
        reason = self.assertDenied(self.guard(bash_event(
            f"git -C {self.repo} merge a; git -C {self.other} merge b", self.elsewhere)), "T-1", "T-7")
        self.assertTrue(reason.startswith("ws guard ("), reason)
        self.assertIn("\nown guard (", reason)

    def test_spawn_in_a_repository_without_a_config_is_judged_with_the_guards_own(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.repo)), "T-1", "Andreas")

    def test_an_allowed_merge_does_not_hide_one_in_another_repository_of_the_same_command(self):
        self.project("p", self.merged("T-1", branch="dev"))
        self.own_repository(self.repo)
        self.assertDenied(self.guard(bash_event(f"git -C {self.repo} merge a; git -C {self.other} merge b",
                                                self.elsewhere)), "T-1")

    def test_a_directory_that_cannot_be_resolved_is_still_refused(self):
        self.own_repository(self.repo)
        self.assertDenied(self.guard(bash_event("cd $SOMEWHERE && git merge topic", self.repo)), "cannot work out")

    def test_the_guards_own_repository_and_its_worktrees_are_judged_with_its_own_config(self):
        self.project("p", self.merged("T-1"))
        git(self.root, "init", "-q", "-b", "feature/x")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        tree = os.path.join(self._tmp.name, "tree")
        git(self.root, "worktree", "add", "-q", "-b", "other", tree)
        self.assertDenied(self.guard(bash_event("git merge topic", self.root)), "T-1")
        self.assertDenied(self.guard(bash_event("git merge feature/x", tree)), "T-1")
        self.project("p", self.ticket("T-2", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-2", tree)), "T-2")

    def test_a_merge_in_another_repository_is_judged_although_the_workspace_config_is_broken(self):
        self.own_repository(self.repo, self.merged("T-7"))
        write_file(self.root, "tracker.toml", "name = [broken\n")
        self.assertDenied(self.guard(bash_event("git merge topic", self.repo)), "T-7", "Thomas")
        self.own_repository(self.repo)
        self.assertAllowed(self.guard(bash_event("git merge topic", self.repo)))

    def test_a_submodule_with_its_own_config_is_judged_with_it(self):
        self.project("p", self.merged("T-1"), self.merged("T-2", branch="dev"))
        sub = os.path.join(self.repo, "sub")
        git(self.repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", self.other, "sub")
        self.own_repository(sub, self.merged("T-7", branch="dev"))
        self.assertNotIn("T-2", self.assertDenied(self.guard(bash_event("git merge topic", sub)), "T-7", "Thomas"))
        self.assertDenied(self.guard(bash_event("git merge topic", self.repo)), "T-1")

    def test_a_submodule_belongs_to_its_superproject_with_a_valid_config(self):
        self.project("p", self.merged("T-1", branch="dev"))
        sub = os.path.join(self.repo, "sub")
        git(self.repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", self.other, "sub")
        self.assertDenied(self.guard(bash_event("git merge dev", sub)), "T-1")  # superproject has no config
        self.own_repository(self.repo, self.merged("T-7", branch="dev"))
        self.assertNotIn("T-1", self.assertDenied(self.guard(bash_event("git merge dev", sub)), "T-7", "Thomas"))
        write_config(self.repo, "")  # an invalid superproject config does not count
        self.assertDenied(self.guard(bash_event("git merge dev", sub)), "T-1")

    def test_a_submodule_of_the_guards_own_repository_is_judged(self):
        self.project("p", self.merged("T-1", branch="dev"))
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        git(self.root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", self.other, "sub")
        self.assertDenied(self.guard(bash_event("git merge dev", os.path.join(self.root, "sub"))), "T-1")

    def test_a_symlinked_path_into_a_repository_with_its_own_config_is_judged_with_it(self):
        self.own_repository(self.repo, self.merged("T-7"))
        link = os.path.join(self._tmp.name, "link")
        os.symlink(self.repo, link)
        self.assertDenied(self.guard(bash_event("git merge topic", link)), "T-7", "Thomas")

    def test_an_empty_or_invalid_tracker_toml_counts_as_none(self):
        self.project("p", self.merged("T-1"), self.ticket("T-2", "[status: new]"))
        for text in ("", "name = [broken\n", 'name = "own"\n'):
            write_config(self.repo, text)
            self.assertDenied(self.guard(bash_event("git merge topic", self.repo)), "T-1")
            self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.repo)), "T-2")

    def test_non_string_command_passes(self):
        event = bash_event("x", self.repo)
        event["tool_input"] = {}
        self.assertAllowed(self.guard(event))


class ShellWriteFormsTest(GuardCase):
    """The shell forms that write a file, seen by the tracker-write check (W-113) from a session in the tracker
    folder: quoting, redirects, substitutions, scripts and heredocs (the forms the task-file check of W-89 and W-98
    covered before W-117 removed it)."""

    def setUp(self):
        super().setUp()
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        self.tracker = add_tracker(self.root, os.path.join(self._tmp.name, "ws-tracker"))
        for rel in ("TASKS.md", "TASKS_Done.md", "projects/p/TASKS.md"):  # script text counts only for these
            write_file(self.tracker, rel, "# Tasks\n")

    def assertWriteRefused(self, command):
        self.assertDenied(self.guard(bash_event(command, self.tracker)), "tracker folder", "task.py")

    def test_separators_inside_quotes_do_not_hide_a_write(self):
        for command in ("sed -i 's/a;b/c/' TASKS.md", "sed -i 's/a/&x/' TASKS.md", "sed -i 's/a|b/c/' TASKS.md",
                        "sed -i \"s/a/b\\n;c/\" projects/p/TASKS.md && sed -n '/W/p' TASKS.md",
                        "echo 'a;b' >> TASKS.md", "echo \"x|y\" >| TASKS_Done.md"):
            with self.subTest(command=command):
                self.assertWriteRefused(command)

    def test_substitutions_and_every_redirect_form_are_seen(self):
        for command in ("sed -i s/x/$(date)/ TASKS.md", "tee >(cat) TASKS.md",
                        "echo hi >& TASKS.md", "echo hi &> TASKS.md", "echo hi &>> projects/p/TASKS_Done.md",
                        "sed -i 's/a/b/' TASKS.md>/dev/null", "echo x > \"TASKS.md\"", "echo x 2>>TASKS.md",
                        "x=$(echo y > TASKS.md)"):
            with self.subTest(command=command):
                self.assertWriteRefused(command)

    def test_a_quoted_task_file_command_is_no_write(self):
        for command in ("echo 'sed -i s/a/b/ TASKS.md' > /tmp/notes.md", "git log --grep 'TASKS.md; sed -i x TASKS.md'",
                        "git log --grep 'fix > TASKS.md'", "echo '>>' TASKS.md", "cat TASKS.md 2>&1 | head",
                        "grep x TASKS.md > /tmp/out.md", "wc -l < TASKS.md > /tmp/n.md"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.tracker)))

    def test_script_writing_a_task_file_is_refused(self):
        self.assertWriteRefused('python3 - <<\'EOF\'\nP = "projects/p/TASKS.md"\nopen(P, "w").write(text)\nEOF')
        self.assertWriteRefused("python3 -c 'import pathlib; pathlib.Path(\"TASKS.md\").write_text(\"\")'")

    def test_script_naming_a_task_file_as_a_path_and_writing_is_refused(self):
        for command in (
                "python3 - <<'EOF'\np='TASKS.md'\ns=open(p).read()\nopen(p,'w').write(s)\nEOF",
                "cd projects/p && python3 - <<'EOF'\np = 'TASKS.md'\nopen(p, 'w').write('')\nEOF",
                "python3 - <<'EOF'\np='projects/p/TASKS.md'\ns=open(p).read()\nopen(p,'w').write(s)\nEOF",
                "python3 - TASKS.md <<'EOF'\nimport sys\np = sys.argv[1]\nopen(p, 'w').write('')\nEOF",
                "python3 - <<'EOF'\nroot = '.'\nopen(f\"{root}/TASKS_Done.md\", 'w').write('')\nEOF",
                "python3 - <<'EOF'\nbase = 'projects/p'\nopen(base + '/TASKS.md', 'a').write('x')\nEOF",
                "uv run python3 -c \"open('TASKS.md', 'w').write('')\""):
            with self.subTest(command=command):
                self.assertWriteRefused(command)

    def test_a_script_that_joins_a_tracker_folder_and_a_file_name_is_refused(self):
        for script in (f"T = '{self.tracker}'\nopen(T + '/projects/p/TASKS.md', 'w')",
                       f"T = '{self.tracker}'\nopen(f'{{T}}/projects/p/TASKS.md', 'w')",
                       f"import os\nopen(os.path.join('{self.tracker}', 'TASKS.md'), 'w')",
                       f"from pathlib import Path\n(Path('{self.tracker}') / 'TASKS.md').write_text('')"):
            with self.subTest(script=script):
                self.assertDenied(self.guard(bash_event(f"python3 - <<'EOF'\n{script}\nEOF", self.root)), "TASKS.md")

    def test_a_script_that_names_existing_files_by_a_pattern_is_refused(self):
        opens_all = "import sys\nfor p in sys.argv[1:]: open(p, 'w')"
        for args, script in (("- projects/*/TASKS.md", opens_all),
                             (f"- {self.tracker}/TASKS{{,_Done}}.md", opens_all),
                             ("-", "import glob\nfor f in glob.glob('projects/*/TASKS.md'): open(f, 'w')"),
                             ("-", f"for f in Path('{self.tracker}').rglob('*.md'): f.write_text('')"),
                             ("-", f"T = '{self.tracker}'\nopen('%s/TASKS.md' % T, 'w')")):
            with self.subTest(args=args, script=script):
                self.assertWriteRefused(f"python3 {args} <<'EOF'\n{script}\nEOF")

    def test_a_script_that_puts_a_path_together_from_several_parts_is_refused(self):  # W-129
        write_file(self.tracker, "tools/tracker/task.py", "")
        for script in (f"T = Path('{self.tracker}')\n(T / 'tools' / 'tracker' / 'task.py').write_text('')",
                       f"open(os.path.join('{self.tracker}', 'projects', 'p', 'TASKS_Done.md'), 'w')"):
            with self.subTest(script=script):
                self.assertDenied(self.guard(bash_event(f"python3 - <<'EOF'\n{script}\nEOF", self.root)),
                                  "tracker folder")

    def test_folder_links_in_the_tracker_folder_do_not_multiply_the_paths_of_a_script(self):  # W-129
        os.symlink(".", os.path.join(self.tracker, "a"))
        os.symlink("..", os.path.join(self.tracker, "projects", "up"))
        script = f"T = '{self.tracker}'\nx = ['a', 'projects', 'up', 'p']\nopen('/tmp/x', 'w').write('')"
        started = time.monotonic()
        self.assertAllowed(self.guard(bash_event(f"python3 - <<'EOF'\n{script}\nEOF", self.root)))
        self.assertLess(time.monotonic() - started, 5)

    def test_script_text_naming_no_existing_tracker_file_passes(self):  # W-120, W-108 scenario 3
        write_file(self.tracker, "tools/tracker/task.py", "")
        for script in ("open('/tmp/agents.md', 'w').write(s.replace('projects/p', 'x'))",        # a folder there
                       "s = s.replace('see tools/tracker', 'tools/tracker')\nopen('/tmp/agents.md', 'w').write(s)",
                       "folder = 'tools/tracker'\nopen('/tmp/agents.md', 'w').write(folder)",
                       "open('/tmp/x', 'w').write('')",                                        # the open mode 'w'
                       "open('/tmp/x', 'w').write(s.replace('**', '*'))",                      # no file pattern
                       "import glob\nopen('/tmp/x', 'w').write(str(glob.glob('docs/*.md')))",   # matches nothing
                       "open('new.md', 'w').write('')"):                                       # a new file
            for command in (f"python3 - <<'EOF'\n{script}\nEOF", f'python3 -c "{script}"'):
                with self.subTest(command=command):
                    self.assertAllowed(self.guard(bash_event(command, self.tracker)))
        self.assertAllowed(self.guard(bash_event("python3 - projects/p <<'EOF'\nopen('/tmp/x', 'w')\nEOF",
                                                 self.tracker)))  # an argument naming a folder

    def test_a_heredoc_body_belongs_to_its_own_command(self):
        # review P9: the text of a file written by `cat` is no part of the script that runs after it.
        command = ("cat > /tmp/x.py <<'A'\np = '../ws-tracker/TASKS.md'\nA\npython3 - <<'EOF'\n"
                   "open('/tmp/y', 'w').write('')\nEOF")
        self.assertAllowed(self.guard(bash_event(command, self.root)))

    def test_python_i_is_no_in_place_flag(self):
        # review S4
        self.assertWriteRefused("python3 -i -c \"open('TASKS.md', 'w')\"")

    def test_shell_writes_to_a_task_file_or_its_done_history_are_refused(self):
        for command in ("sed -i 's/a/b/' TASKS.md", "perl -pi -e 's/a/b/' projects/p/TASKS.md",
                        "echo x >> projects/p/TASKS_Done.md", "printf x > TASKS.md",
                        "git diff | tee TASKS.md", "cp /tmp/x projects/p/TASKS.md", "mv new.md TASKS_Done.md",
                        "cd projects/p && truncate -s 0 TASKS.md", "sed --in-place 's/a/b/' TASKS.md",
                        "echo x >| TASKS.md", "dd if=/dev/null of=projects/p/TASKS.md", "mv TASKS.md /tmp/old.md",
                        "git checkout -- TASKS.md", "git restore projects/p/TASKS_Done.md",
                        "git stash push -- TASKS.md"):
            with self.subTest(command=command):
                self.assertWriteRefused(command)

def edit_event(tool, path, cwd):
    """Claude Code PreToolUse input of a file tool: Edit and Write name the file `file_path`, NotebookEdit
    `notebook_path`."""
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    return {"session_id": "s1", "transcript_path": "/tmp/t.jsonl", "cwd": cwd, "permission_mode": "default",
            "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {key: path}}


class TrackerWriteGuardTest(GuardCase):
    """W-113: agents change the tracker folder only through task.py; the guard refuses an edit-tool or shell write to
    any file in it. Andreas's own edits outside agent tools never reach the guard."""

    def setUp(self):
        super().setUp()
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        self.tracker = add_tracker(self.root, os.path.join(self._tmp.name, "ws-tracker"))
        write_file(self.tracker, "TASKS.md", "# Tasks\n\n## Open\n- [ ] W-1 Plain workspace task\n")
        write_file(self.tracker, "projects/p/TASKS.md", "# Tasks\n")

    def assertTrackerRefused(self, out):
        return self.assertDenied(out, "tracker folder", "task.py")

    def test_edit_tools_on_a_tracker_file_are_refused(self):
        for tool, path in (("Edit", os.path.join(self.tracker, "TASKS.md")),
                           ("Write", os.path.join(self.tracker, "projects/p/TASKS_Done.md")),
                           ("Write", os.path.join(self.tracker, "notes.txt")),
                           ("NotebookEdit", os.path.join(self.tracker, "n.ipynb"))):
            for cwd in (self.root, self.tracker):
                with self.subTest(tool=tool, path=path, cwd=cwd):
                    self.assertTrackerRefused(self.guard(edit_event(tool, path, cwd)))

    def test_a_relative_path_is_taken_from_the_cwd(self):
        self.assertTrackerRefused(self.guard(edit_event("Edit", "TASKS.md", self.tracker)))
        self.assertTrackerRefused(self.guard(edit_event("Edit", "../ws-tracker/TASKS.md", self.root)))

    def test_edit_tools_outside_the_tracker_folder_pass(self):
        for path in (os.path.join(self.root, "TASKS.md"), os.path.join(self.root, "README.md"),
                     os.path.join(self.elsewhere, "TASKS.md"), os.path.join(self._tmp.name, "ws-tracker-x", "a.md")):
            with self.subTest(path=path):
                self.assertAllowed(self.guard(edit_event("Edit", path, self.root)))

    def test_shell_writes_into_the_tracker_folder_are_refused(self):
        t = self.tracker
        for command, cwd in (("echo x > ../ws-tracker/TASKS.md", self.root),
                             (f"sed -i 's/a/b/' {t}/TASKS.md", self.root),
                             ("cd ../ws-tracker && printf x >> notes.txt", self.root),
                             ("echo x >> notes.txt", t),
                             ("cp /tmp/x ../ws-tracker/a.md", self.root),
                             ("rm ../ws-tracker/a.txt", self.root),
                             (f"rm -rf {t}", self.root),
                             ("git checkout -- TASKS.md", t),
                             ("python3 -c 'open(\"../ws-tracker/TASKS.md\", \"w\").write(\"\")'", self.root),
                             ("python3 - <<'EOF'\nopen('projects/p/TASKS.md', 'w')\nEOF", t),
                             ("sed -i -e 's/a/b/' TASKS.md", t),
                             ("git reset --hard", t),            # throws away Andreas's uncommitted hand edits
                             ("git clean -fd", t),
                             ("git -C ../ws-tracker checkout -- TASKS.md", self.root),
                             ("git -C ../ws-tracker reset --hard HEAD", self.root)):
            with self.subTest(command=command, cwd=cwd):
                self.assertTrackerRefused(self.guard(bash_event(command, cwd)))

    def test_options_and_scripts_are_no_paths_in_the_tracker_folder(self):  # review: cwd in the tracker folder
        for command in ("sed -i 's/a/b/' /tmp/x.txt", "sed -i 's|a|b|' /tmp/x.txt", "rm -f /tmp/x.txt",
                        "echo hi | tee -a /tmp/o.txt", "perl -pi -e 's|a|b|' /tmp/x.txt", "git status",
                        "git -C /tmp reset --hard"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.tracker)))

    def test_the_refusal_names_the_path_not_the_option(self):
        reason = self.assertTrackerRefused(self.guard(bash_event("dd if=/dev/zero of=../ws-tracker/x", self.root)))
        self.assertIn("writes ../ws-tracker/x in", reason)
        self.assertNotIn("of=", reason)

    def test_the_tracker_tooling_folder_is_no_hint(self):  # `scripts/tracker/` names no tracker folder
        self.assertAllowed(self.guard(bash_event("python3 scripts/tracker/task.py close W-1 x 2>&1", self.root)))

    def test_git_commands_that_change_the_tracker_folder_are_refused(self):
        """W-121 (W-107 user story 8): an agent's `git add`/`commit`/`merge`/… in the tracker folder would commit
        a decider's hand edits under its own change; only task.py commits there."""
        t = self.tracker
        for command, cwd in (("git -C ../ws-tracker commit -qam x", self.root),
                             ("git -C ../ws-tracker add TASKS.md", self.root),
                             ("cd ../ws-tracker && git commit -am x", self.root),
                             ("git merge --no-ff side", t),
                             ("git rebase main", t),
                             ("git -c user.name=x -C ../ws-tracker cherry-pick abc", self.root),
                             ("touch ../ws-tracker/new.md", self.root),
                             ("ln -s /tmp/x ../ws-tracker/link.md", self.root),
                             ("patch -p1 < /tmp/fix.diff", t),
                             ("(cd ../ws-tracker && git commit -qm x)", self.root),
                             ("git --git-dir=../ws-tracker/.git --work-tree=../ws-tracker add -A", self.root),
                             ("git --work-tree ../ws-tracker add -A", self.root),
                             ("git branch -D side", t), ("git worktree remove ../x", t), ("git stash", t),
                             ("git config user.name x", t), ("git remote add o url", t)):
            with self.subTest(command=command, cwd=cwd):
                self.assertTrackerRefused(self.guard(bash_event(command, cwd)))

    def test_fast_forward_pulls_and_pushes_without_force_pass_in_the_tracker_folder(self):  # W-108 scenario 2
        t = self.tracker
        for command, cwd in (("git pull --ff-only", t), ("git -C ../ws-tracker pull --ff-only -q", self.root),
                             ("cd ../ws-tracker && git pull --ff-only origin tracker", self.root),
                             ("git pull -q --ff-only 2>&1 | tail -1", t),
                             ("git pull --ff-only -qv --all --jobs=4 --no-edit --no-autostash -4", t),
                             ("git pull --ff-only origin", t), ("git pull --ff-only origin refs/heads/tracker", t),
                             ("git push", t), ("git push origin tracker", t), ("git push -u origin HEAD:tracker", t),
                             ("git -C ../ws-tracker push -q", self.root), ("git push --follow-tags", t),
                             ("git push -o ci.skip-fd origin tracker", t), ("git push --no-force-with-lease", t)):
            with self.subTest(command=command, cwd=cwd):
                self.assertAllowed(self.guard(bash_event(command, cwd)))

    def test_other_pulls_are_refused_naming_ff_only(self):
        for command in ("git pull", "git pull origin tracker", "git pull --rebase", "git pull --no-ff",
                        "git pull --ff-only --no-ff", "git pull --ff-only --rebase", "git pull --ff-only --autostash",
                        "git pull --ff-only origin tracker:other", "git pull --ff-only origin a/x:b/y",
                        "git pull --ff-only $X", "git pull --ff-only origin +tracker",
                        "git pull -- --ff-only"):
            with self.subTest(command=command):
                reason = self.assertTrackerRefused(self.guard(bash_event(command, self.tracker)))
                self.assertIn("git pull --ff-only", reason)

    def test_a_pull_from_anywhere_but_the_tracker_branch_of_a_remote_is_refused(self):  # W-129: a merge in disguise
        for words in (". topic", "origin topic", "origin tracker topic", "../ws tracker", "/tmp/ws tracker", "..",
                      "git@example.invalid:ws.git tracker", "file:///tmp/ws tracker", "origin HEAD"):
            with self.subTest(words=words):
                self.assertTrackerRefused(self.guard(bash_event(f"git pull --ff-only {words}", self.tracker)))

    def test_pushes_that_force_or_delete_are_refused(self):
        for options in ("-f", "--force", "--force-with-lease", "--force-with-lease=tracker:abc", "--forc",
                        "-uf origin x", "-fu origin x", "--force-if-includes", "-d origin x", "--delete origin x",
                        "--del origin x", "--mirror", "--prune", "origin +tracker", "origin +HEAD:tracker",
                        "origin :tracker", "origin HEAD:x +tracker", "origin $REF", "origin {+tracker,x}",
                        "origin {--force,tracker}"):
            with self.subTest(options=options):
                self.assertTrackerRefused(self.guard(bash_event(f"git push {options}", self.tracker)))

    def test_a_push_or_pull_with_remote_settings_of_its_own_is_refused(self):  # they can force or mirror
        for command in ("git -c remote.origin.mirror=true push", "git -c Remote.origin.push=+refs/heads/tracker push",
                        "git --config-env=remote.origin.mirror=X push",
                        "git -c remote.origin.fetch=+a:b pull --ff-only",
                        "git -c include.path=/tmp/x pull --ff-only",
                        "git -c branch.tracker.merge=refs/heads/topic pull --ff-only",
                        "git -c url./tmp/ws.insteadOf=git@x:ws pull --ff-only"):
            with self.subTest(command=command):
                self.assertTrackerRefused(self.guard(bash_event(command, self.tracker)))
        self.assertAllowed(self.guard(bash_event("git -c user.name=x push", self.tracker)))

    def test_a_push_of_other_work_to_the_tracker_branch_is_refused_from_every_checkout(self):  # W-129 F4
        side = os.path.join(self._tmp.name, "ws-side")
        git(self.root, "worktree", "add", "-q", "-b", "side", side)
        for cwd in (self.root, side, self.tracker):
            for words in ("origin side:tracker", "origin side:refs/heads/tracker", "origin x side:heads/tracker",
                          "-o ci.skip origin side:tracker", "origin $B:tracker", "origin {side:tracker,x}",
                          "origin abc1234:tracker", "git@example.invalid:ws.git side:tracker",
                          "origin refs/heads/s*:refs/heads/t*"):
                with self.subTest(words=words, cwd=cwd):
                    reason = self.assertTrackerRefused(self.guard(bash_event(f"git push {words}", cwd)))
                    if not (cwd == self.tracker and {"$", "{"} & set(words)):  # the folder's own rule comes first
                        self.assertIn("Andreas to land it", reason)
        for command in ("git push origin HEAD:tracker", "git push origin @:tracker",
                        "cd ../ws-side && git push origin HEAD:tracker", "bash -c 'git push origin HEAD:tracker'",
                        "git -C ../ws-side push origin HEAD:tracker", "cd $X && git push origin HEAD:tracker",
                        "git fetch && git push origin HEAD:tracker"):
            with self.subTest(command=command):
                self.assertTrackerRefused(self.guard(bash_event(command, self.root)))

    def test_a_push_that_overwrites_or_deletes_the_tracker_branch_is_refused_from_every_checkout(self):  # W-129 F4
        for words in ("-f origin tracker", "--force origin tracker:tracker", "origin +tracker", "origin :tracker",
                      "--delete origin tracker", "-d origin x refs/heads/tracker", "--force-with-lease origin tracker",
                      "--mirror", "--mir", "--all --force", "-f --branches", "-f origin :", "origin +:",
                      "origin +refs/heads/*:refs/heads/*"):
            with self.subTest(words=words):
                self.assertTrackerRefused(self.guard(bash_event(f"git push {words}", self.root)))

    def test_other_pushes_pass_outside_the_tracker_folder(self):
        for command in ("git push", "git push origin main", "git push -f origin side", "git push -u origin HEAD",
                        "git push origin tracker", "git push -u origin tracker:refs/heads/tracker", "git push --all",
                        "git push origin side:tracker-x", "git push origin tracker:backup", "git push --force",
                        "git push --delete origin side", "git push origin $B", "git push -o HEAD:tracker origin main",
                        "git push origin refs/heads/*:refs/heads/*", "git stash push -m x:tracker",
                        "git commit -F - <<E\ngit push origin side:tracker\nE",
                        "git commit -m 'git push origin side:tracker'"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.root)))

    def test_git_calls_behind_shell_keywords_groups_and_comments_are_judged(self):  # W-108 whole review
        for command in ("for i in 1 2; do git push origin HEAD:tracker && break; done",
                        "if true; then git -C ../ws-tracker reset --hard; fi",
                        "while ! git push origin x:tracker; do :; done",
                        "if true; then :; else sed -i s/a/b/ ../ws-tracker/TASKS.md; fi",
                        "(cd ../ws-tracker && git pull --ff-only) && git push origin HEAD:tracker",
                        "# don't\ngit push origin main:tracker", "git push origin main:tracker # fine",
                        "git push origin $(git rev-parse HEAD):tracker", "git push origin HEAD:tracker>/dev/null",
                        "bash <<'E'\ngit push origin main:tracker\nE", "echo \"a << b\"\ngit push origin main:tracker",
                        "git commit -m \"$(cat <<'E'\nmsg\nE\n)\" && bash <<'E'\ngit push origin main:tracker\nE",
                        "cat <<\\E\nx\nE\nbash <<'X'\ngit push origin main:tracker\nX",
                        "(cd ../ws-tracker && case $x in a) git commit -qam x;; esac)",
                        "bash -c \"$(cat <<'E'\ngit push origin main:tracker\nE\n)\"",
                        "eval \"$(cat <<'E'\ngit push origin main:tracker\nE\n)\"",
                        "cat <<E | bash\ngit push origin main:tracker\nE",
                        "sudo bash <<E\ngit push origin x:tracker\nE",
                        "bash <(cat <<E\ngit push origin x:tracker\nE\n)", "git push tag x:tracker",
                        "source /dev/stdin <<E\ngit push origin x:tracker\nE",
                        "echo ${X:-\"${Y}\"}; git push origin HEAD:tracker",
                        "B=${1:-\"${B}\"}\ngit push origin HEAD:tracker", "echo ${X%'}'}; git push origin @:tracker",
                        "echo \"uses <<E\"\ngit push origin x:tracker\ncat <<E\nx\nE",
                        "echo 'a' # uses <<E\ngit push origin x:tracker\ncat <<E\nx\nE",
                        "cat <<E 2>/dev/null | bash\ngit push origin x:tracker\nE",
                        "bash -euo pipefail <<E\ngit push origin x:tracker\nE",
                        "cat <<E | bash -eu -o pipefail\ngit push origin x:tracker\nE",
                        "bash +x <<E\ngit push origin x:tracker\nE",
                        "tee x.sh <<E | bash\ngit push origin x:tracker\nE",
                        "echo ${x/ #/-}; git push origin HEAD:tracker",
                        "bash -c 'cd ../ws-tracker'; git push origin HEAD:tracker",
                        "# uses <<E\ngit push origin x:tracker\ncat <<E\nx\nE",
                        "cat <<< foo\ngit push origin main:tracker", "(cd ../ws-tracker; git commit -qam x)"):
            with self.subTest(command=command):
                self.assertTrackerRefused(self.guard(bash_event(command, self.root)))
        self.assertTrackerRefused(self.guard(bash_event(
            f"git --git-dir={self.root}/.git push origin main:tracker", self.elsewhere)))

    def test_a_group_that_pulls_the_tracker_leaves_the_rest_of_the_command_alone(self):  # W-108 scenario 2
        for command in ("(cd ../ws-tracker && git pull --ff-only); git commit -m x",
                        "(cd ../ws-tracker && git pull --ff-only -q) && git add -A && git commit -qm x",
                        "X=$(cd ../ws-tracker && git rev-parse HEAD); git commit -m $X",
                        "git commit -m \"$(cat <<'E'\ngit push origin x:tracker\nE\n)\" && bash <<'E'\necho\nE",
                        "cat > n.md <<'E'\ngit push origin x:tracker\nE\nbash tests.sh",
                        "cat <<'E'\ngit push origin x:tracker\nE\nbash tests.sh",
                        "cat <<'E' | tee n.md\ngit push origin x:tracker\nE\nbash tests.sh",
                        "echo ${X:-\"${Y}\"}; echo \"; git push origin x:tracker ;\"",
                        "git push --dry-run origin side:tracker", "git push -n origin side:tracker",
                        "git push -f origin side # leave tracker alone", "git push -f origin tag tracker"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.root)))

    def test_a_script_path_with_a_placeholder_in_its_middle_is_refused(self):  # lost in W-125
        t = "../ws-tracker"
        for script in (f"p='p'\nopen(f'{t}/projects/{{p}}/TASKS.md', 'w').write('')",
                       f"open('{t}/projects/%s/TASKS.md' % 'p', 'w').write('')",
                       f"open('{t}/projects/{{}}/TASKS.md'.format('p'), 'w').write('')",
                       f"from pathlib import Path\nPath(f'{self.tracker}/projects/{{p}}/TASKS.md').write_text('')",
                       f"T='{t}'\nopen(f'{{T}}/projects/{{p}}/TASKS.md', 'w').write('')",
                       f"from pathlib import Path\nPath('{t}/TASKS.md').open('w').write('')",
                       f"open('{t}/TASKS.md', mode='w').write('')"):
            with self.subTest(script=script):
                self.assertTrackerRefused(self.guard(bash_event(f"python3 - <<'E'\n{script}\nE", self.root)))
        for script in (f"T='{t}'\nopen(f'/tmp/{{n}}/notes.md', 'w').write(T)",
                       f"s=open('{t}/TASKS.md', mode='r').read()\nprint(f'{{s}}.md')"):
            with self.subTest(script=script):
                self.assertAllowed(self.guard(bash_event(f"python3 - <<'E'\n{script}\nE", self.elsewhere)))

    def test_a_long_command_that_names_git_on_every_line_is_judged_fast(self):
        start = time.monotonic()
        self.assertAllowed(self.guard(bash_event("cat > notes.md <<'E'\n" + "git status\n" * 5000 + "E", self.root)))
        self.assertLess(time.monotonic() - start, 5)

    def test_a_branch_named_tracker_of_a_repository_without_a_tracker_is_no_concern(self):
        other = os.path.join(self._tmp.name, "other")
        os.makedirs(other)
        git(other, "init", "-q", "-b", "tracker")
        for cwd in (other, self.elsewhere):
            self.assertAllowed(self.guard(bash_event("git push -f origin side:tracker", cwd)))

    def test_git_commands_that_only_read_the_tracker_folder_pass(self):
        t = self.tracker
        for command, cwd in (("git status --short", t), ("git -C ../ws-tracker diff HEAD", self.root),
                             ("git log --oneline -3", t), ("git -C ../ws-tracker show HEAD:TASKS.md", self.root),
                             ("git fetch origin tracker", t), ("git rev-parse HEAD", t),
                             ("git branch", t), ("git branch --show-current", t), ("git branch -a -v", t),
                             ("git worktree list", t), ("git remote -v", t), ("git remote get-url origin", t),
                             ("git config --get user.name", t), ("git config -l", t), ("git reflog", t),
                             ("git show-ref", t), ("git stash list", t),
                             ("git commit -qm x", self.root)):  # a commit in the checkout itself is no business here
            with self.subTest(command=command, cwd=cwd):
                self.assertAllowed(self.guard(bash_event(command, cwd)))

    def test_reading_the_tracker_and_writing_elsewhere_pass(self):
        t = self.tracker
        for command, cwd in (("cat ../ws-tracker/TASKS.md", self.root),
                             ("grep -n W-1 TASKS.md > /tmp/out.txt", t),
                             ("cp ../ws-tracker/TASKS.md /tmp/copy.md", self.root),
                             ("git -C ../ws-tracker log --oneline > /tmp/log.txt", self.root),
                             ("echo x > notes.txt", self.root),
                             (f'python3 {self.root}/scripts/tracker/task.py close W-1 "x" 2>&1', t),
                             ("echo 'ws-tracker' > /tmp/name.txt", self.root)):
            with self.subTest(command=command, cwd=cwd):
                self.assertAllowed(self.guard(bash_event(command, cwd)))

    def test_a_broken_guard_lets_file_tools_pass_and_says_so(self):
        alone = os.path.join(self._tmp.name, "alone")
        os.makedirs(alone)
        with open(GUARD, encoding="utf-8") as f:
            write_file(alone, "guard.py", f.read())   # no tasklib.py beside it: every check fails
        event = edit_event("Edit", os.path.join(self.tracker, "TASKS.md"), self.root)
        r = subprocess.run([sys.executable, os.path.join(alone, "guard.py"), "--root", self.root],
                           input=json.dumps(event), capture_output=True, text=True, timeout=30)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertIn("internal error", r.stderr)

    def test_a_repository_without_a_tracker_folder_is_not_touched(self):
        shutil.rmtree(self.tracker)
        git(self.root, "worktree", "prune")
        self.assertAllowed(self.guard(edit_event("Edit", os.path.join(self.root, "TASKS.md"), self.root)))


if __name__ == "__main__":
    unittest.main()
