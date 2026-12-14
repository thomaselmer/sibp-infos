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
import unittest

from helpers import (GUARD, GUARD_COMMAND, add_tracker, claude_spawn, codex_spawn, git, guard_process, install_guard,
                     write_config, write_file)

GRILLED = "Status: grilled (docs/Design.md, Andreas 2026-11-30)\n"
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

    def project(self, name, *entries, spec_status=GRILLED):
        """projects/<name>/TASKS.md with the entries; every ticket doc docs/t/<id>.md names spec docs/S.md."""
        for e in entries:
            tid = e.split()[3]
            self.write(f"projects/{name}/docs/t/{tid}.md", f"# {tid}\n\nSpec: `docs/S.md`.\n")
        self.write(f"projects/{name}/docs/S.md", "# Spec\n\n" + spec_status)
        self.write(f"projects/{name}/TASKS.md", "# Tasks\n\n## Open\n" + "".join(e + "\n" for e in entries))

    def ticket(self, tid, marker="", extra=""):
        return f"- [ ] {tid} Ticket {marker}{extra} (`docs/t/{tid}.md`)"

    def guard(self, event, raw=None, start=None, args=()):
        """The guard's stdout for `event` (or the text `raw`); `start`: the session's start folder (helpers)."""
        r = guard_process(self.root, raw if raw is not None else json.dumps(event), start, args)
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

    def test_ready_ticket_with_confirmed_diagnosis_passes(self):
        # W-104: a /diagnosing-bugs fix whose diagnosis Andreas confirmed needs no grilled spec.
        self.project("p", self.ticket("T-1", "[status: ready]"),
                     spec_status="Status: diagnosed (TASKS.md T-1, Andreas 2026-12-14)\n")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)))

    def test_ready_ticket_with_ungrilled_spec_is_refused(self):
        self.project("p", self.ticket("T-1", "[status: ready]"), spec_status="Status: draft\n")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "not grilled",
                          "docs/S.md")

    def test_ready_ticket_without_a_spec_is_refused(self):
        self.write("projects/p/TASKS.md", "# Tasks\n\n## Open\n- [ ] T-1 Ticket [status: ready]\n")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "no spec")

    def test_ready_ticket_whose_spec_file_is_missing_is_refused(self):
        self.project("p", self.ticket("T-1", "[status: ready]"))
        os.remove(os.path.join(self.root, "projects/p/docs/S.md"))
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
                     spec_status="Status: draft\n")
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
        self.write("docs/S.md", "# Spec\n\n" + GRILLED)
        self.write("docs/t/W-2.md", "# W-2\n\nSpec: `docs/S.md`.\n")
        self.write("TASKS.md", "# Tasks\n\n## Open\n- [ ] W-1 Plain\n- [ ] W-2 T [status: ready] (`docs/t/W-2.md`)\n")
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

    def test_a_bad_argument_never_blocks_and_the_guard_still_judges(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        for args in (("--tool", "vim"), ("--tool",), ("--bogus", "x"), ("--root",), ("stray",)):
            with self.subTest(args=args):
                r = guard_process(self.root, json.dumps(claude_spawn("Ticket: T-1", self.elsewhere)), args=args)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertDenied(r.stdout, "T-1")
                self.assertIn("ignored", r.stderr)

    def test_the_tool_names_match_those_of_hookfiles(self):
        import guard
        import hookfiles
        self.assertEqual((guard.CLAUDE, guard.CODEX), (hookfiles.CLAUDE, hookfiles.CODEX))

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


class WorktreeCopiesTest(GuardCase):
    """W-106: every worktree of a repository has its own copy of a task file; a spawn is judged on the furthest
    state over all copies (status only moves forward), wherever the session runs."""

    REVIEWED = "[status: reviewed docs/reviews/T-1_Review.md abc1234 2026-12-14]"

    def setUp(self):
        super().setUp()
        self.project("p", self.ticket("T-1", "[status: ready]"),
                     self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        self.tree = os.path.join(self._tmp.name, "ws-slice")
        git(self.root, "worktree", "add", "-q", "-b", "slice", self.tree)

    def in_tree(self, *entries):
        write_file(self.tree, "projects/p/TASKS.md", "# Tasks\n\n## Open\n" + "".join(e + "\n" for e in entries))

    def test_a_blocker_reviewed_only_in_another_worktree_counts_as_finished(self):
        self.in_tree(self.ticket("T-1", self.REVIEWED), self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.root)))

    def test_a_blocker_reviewed_only_in_the_main_checkout_counts_from_a_stale_worktree(self):
        self.project("p", self.ticket("T-1", self.REVIEWED),
                     self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.tree)))

    def test_a_blocker_unfinished_in_every_copy_is_refused_naming_the_copies_read(self):
        self.in_tree(self.ticket("T-1", "[status: merged 91101c3 slice 2026-12-14]"),
                     self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)), "T-2", "T-1")
        self.assertIn(self.tree, reason)

    def test_a_ticket_ready_only_in_another_worktree_passes(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.in_tree(self.ticket("T-1", "[status: ready]"))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)))

    def test_a_ticket_cut_only_in_another_worktree_passes_with_that_worktrees_spec(self):
        self.in_tree(self.ticket("T-1", "[status: ready]"), self.ticket("T-3", "[status: ready]"))
        write_file(self.tree, "projects/p/docs/t/T-3.md", "# T-3\n\nSpec: `docs/S2.md`.\n")
        write_file(self.tree, "projects/p/docs/S2.md", "# Spec\n\n" + GRILLED)
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-3", self.elsewhere)))

    def test_a_ticket_new_in_every_copy_is_refused(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.in_tree(self.ticket("T-1", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "new")

    def test_a_removed_worktree_folder_is_skipped(self):
        self.in_tree(self.ticket("T-1", self.REVIEWED))
        shutil.rmtree(self.tree)
        self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)), "T-2", "T-1")

    def test_a_blocker_in_another_worktrees_done_history_counts_as_finished(self):
        self.in_tree(self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        write_file(self.tree, "projects/p/TASKS_Done.md", "# Done\n\n- [x] T-1 Old — done 2026-12-14 — ok\n")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)))

    def test_a_ticket_ambiguous_in_another_worktree_skips_that_copy(self):
        self.in_tree(self.ticket("T-1", "[status: ready]"), self.ticket("T-1", "[status: ready]"))
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "T-1", "new")

    def test_a_spec_grilled_only_in_another_worktree_passes_at_equal_status(self):
        self.project("p", self.ticket("T-1", "[status: ready]"), spec_status="Status: draft\n")
        self.in_tree(self.ticket("T-1", "[status: ready]"))
        write_file(self.tree, "projects/p/docs/S.md", "# Spec\n\n" + GRILLED)
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)))

    def test_an_override_recorded_only_in_another_worktree_lets_the_ticket_start(self):
        self.in_tree(self.ticket("T-1", "[status: ready]"),
                     self.ticket("T-2", "[status: ready]", ' [override: Andreas 2026-12-14 "go"]')
                     + " — Blocked by: T-1")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.elsewhere)))

    def test_a_refusal_without_other_copies_of_the_ticket_names_the_worktrees_looked_in(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.in_tree(self.ticket("T-9", "[status: ready]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.elsewhere)), "No other worktree", self.tree)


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

    def in_tracker(self, *entries):
        write_file(self.tracker, "projects/p/TASKS.md", "# Tasks\n\n## Open\n" + "".join(e + "\n" for e in entries))


class TrackerFolderTest(TrackerCase):
    """W-109: a repository with a worktree on branch `tracker` keeps its ticket state there; every spawn is judged on
    the task files of that one folder, wherever the session runs. Ticket docs and specs stay in the checkout."""

    REVIEWED = WorktreeCopiesTest.REVIEWED

    def test_a_blocker_reviewed_only_in_the_tracker_lets_its_successor_spawn_from_every_checkout(self):  # T-89/T-90
        self.in_tracker(self.ticket("T-1", self.REVIEWED),
                        self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        for cwd in (self.root, self.tree, self.tracker, os.path.join(self.root, "projects/p"), self.elsewhere):
            with self.subTest(cwd=cwd):
                self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", cwd)))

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
        self.assertNotIn("Also read the copies", reason)

    def test_a_ticket_missing_from_the_tracker_has_no_entry(self):
        self.in_tracker(self.ticket("T-1", "[status: ready]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.root)), "T-2", "no entry")

    def test_a_blocker_in_the_trackers_done_history_counts_as_finished(self):
        self.in_tracker(self.ticket("T-2", "[status: ready]") + " — Blocked by: T-1")
        write_file(self.tracker, "projects/p/TASKS_Done.md", "# Done\n\n- [x] T-1 Old — done 2026-12-14 — ok\n")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-2", self.root)))

    def test_the_spec_is_read_in_the_checkout_not_in_the_tracker(self):
        self.project("p", self.ticket("T-1", "[status: ready]"), spec_status="Status: draft\n")
        self.in_tracker(self.ticket("T-1", "[status: ready]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.root)), "T-1", "spec docs/S.md is not grilled")
        write_file(self.tracker, "projects/p/docs/S.md", "# Spec\n\n" + GRILLED)   # ignored: specs stay in checkouts
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.root)), "T-1", "not grilled")
        self.write("projects/p/docs/S.md", "# Spec\n\n" + GRILLED)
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
        shutil.rmtree(os.path.join(self.root, "projects/p/docs"))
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
                                   "T-1: Work` names T-1, which is ambiguous: projects/p/TASKS.md:4, "
                                   "projects/q/TASKS.md:4.", "project's directory")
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

    # --- step aside: a repository with its own config and its own guard installed is judged by that guard ----------

    def give_tracker_toml(self, repo, installed=True):
        """A valid config at `repo`; with `installed`, its own guard entry (as the install writes it) for both tools:
        in `.claude/settings.json` and `.codex/config.toml`."""
        write_config(repo)
        if installed:
            self.install_both(repo)

    @staticmethod
    def install_both(repo):
        """The repository's own guard entry, as the install writes it, for both tools."""
        install_guard(repo, ".claude/settings.json")
        install_guard(repo, ".codex/config.toml")

    def own_repository(self, repo, *entries):
        """`repo` with a config of its own (name `own`, decider Thomas, one TASKS.md of T- IDs) and these entries;
        its own guard is not installed."""
        write_config(repo, OWN_CONFIG)
        write_file(repo, "TASKS.md", "# Tasks\n\n## Open\n" + "".join(e + "\n" for e in entries))
        write_file(repo, "docs/S.md", "# Spec\n\n" + GRILLED)
        for e in entries:
            tid = e.split()[3]
            write_file(repo, f"docs/t/{tid}.md", f"# {tid}\n\nSpec: `docs/S.md`.\n")

    # --- judged unguarded: a repository with a valid config but no own guard in the checkout ----------------------

    def test_spawn_in_a_repository_without_its_own_guard_is_judged_with_its_config(self):
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"))
        reason = self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.repo)), "T-1", "new", "Thomas")
        self.assertTrue(reason.startswith("own guard ("), reason)
        self.assertNotIn("Andreas", reason)

    def test_merge_in_a_repository_without_its_own_guard_is_judged_with_its_config_also_via_cd_and_git_c(self):
        self.project("p", self.merged("T-1"))  # the guard's own repository: not what judges here
        self.own_repository(self.repo, self.merged("T-7"))
        for cmd, cwd in (("git merge topic", self.repo), (f"cd {self.repo} && git merge topic", self.elsewhere),
                         (f"git -C {self.repo} merge topic", self.elsewhere)):
            reason = self.assertDenied(self.guard(bash_event(cmd, cwd)), "T-7", "Thomas")
            self.assertTrue(reason.startswith("own guard ("), reason)
            self.assertNotIn("T-1", reason)

    def test_the_own_guard_counts_only_in_the_claude_code_settings_files(self):
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"), self.merged("T-7"))
        claude = (claude_spawn("Ticket: T-1", self.repo), bash_event("git merge topic", self.repo))
        for settings, steps_in in ((".claude/settings.json", True), (".claude/settings.local.json", True),
                                   (".codex/config.toml", False)):
            with self.subTest(settings=settings):
                install_guard(self.repo, settings)
                for event in claude:
                    out = self.guard(event, start=self.repo)
                    self.assertAllowed(out) if steps_in else self.assertDenied(out, "Thomas")
                os.remove(os.path.join(self.repo, settings))

    def test_settings_without_the_guard_entry_do_not_count_as_installed(self):
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"))
        write_file(self.repo, ".claude/settings.json", json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash",
                   "hooks": [{"type": "command", "command": "python3 /elsewhere/guard.py"}]}]}}))
        write_file(self.repo, ".claude/settings.local.json", "{broken")
        write_file(self.repo, ".codex/config.toml", f"# {GUARD_COMMAND}\n")
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.repo)), "T-1", "Thomas")

    def test_a_fresh_worktree_of_a_repository_with_its_own_guard_installed_is_judged(self):
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"), self.merged("T-7", branch="side"))
        install_guard(self.repo, ".claude/settings.local.json")  # personal, not in the commit
        git(self.repo, "add", "TASKS.md", "tracker.toml", "docs")
        git(self.repo, "commit", "-q", "-m", "tracker")
        tree = os.path.join(self._tmp.name, "repo-tree")
        git(self.repo, "worktree", "add", "-q", "-b", "side", tree)
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", self.repo), start=self.repo))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", tree), start=tree), "T-1", "Thomas")
        self.assertDenied(self.guard(bash_event("git merge topic", tree), start=tree), "T-7", "Thomas")

    def test_a_named_project_ticket_of_a_repository_without_its_own_guard_is_judged_with_its_config(self):
        self.write("local-paths.md", f"| Item | Path |\n|---|---|\n| p (main) | `{self.repo}` |\n")
        self.project("p", self.ticket("T-1", "[status: ready]"))  # the workspace's own entry does not count here
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: p T-1", self.root)), "T-1", "new", "Thomas")
        install_guard(self.repo)
        self.assertAllowed(self.guard(claude_spawn("Ticket: p T-1", self.root), start=self.repo))

    def multi_repository(self, repo, **projects):
        """`repo` with a config of its own (name `multi`, decider Thomas, `projects/*/TASKS.md` of T- IDs) and these
        entries per project; its own guard is not installed."""
        write_config(repo, 'name = "multi"\ndeciders = ["Thomas"]\n\n[[tasks]]\npath = "projects/*/TASKS.md"\n'
                     'prefix = "T-"\n')
        for name, entries in projects.items():
            base = f"projects/{name}"
            write_file(repo, f"{base}/TASKS.md", "# Tasks\n\n## Open\n" + "".join(e + "\n" for e in entries))
            write_file(repo, f"{base}/docs/S.md", "# Spec\n\n" + GRILLED.replace("Andreas", "Thomas"))
            for e in entries:
                tid = e.split()[3]
                write_file(repo, f"{base}/docs/t/{tid}.md", f"# {tid}\n\nSpec: `docs/S.md`.\n")

    def test_tickets_in_an_unguarded_repository_are_looked_up_in_the_project_of_the_cwd_or_the_named_one(self):
        self.multi_repository(self.repo, a=[self.ticket("T-1", "[status: ready]")],
                              b=[self.ticket("T-1", "[status: new]")])
        in_a, in_b = os.path.join(self.repo, "projects", "a"), os.path.join(self.repo, "projects", "b")
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", in_a)))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", in_b)), "T-1", "new", "Thomas")
        self.assertAllowed(self.guard(claude_spawn("Ticket: a T-1", in_b)))
        self.assertDenied(self.guard(claude_spawn("Ticket: b T-1", self.repo)), "T-1", "new", "Thomas")

    def test_a_named_project_ticket_judged_in_its_unguarded_repository_is_looked_up_in_that_project(self):
        self.write("local-paths.md", f"| Item | Path |\n|---|---|\n| a (main) | `{self.repo}` |\n")
        self.project("a")
        self.multi_repository(self.repo, a=[self.ticket("T-1", "[status: ready]")],
                              b=[self.ticket("T-1", "[status: new]")])
        self.assertAllowed(self.guard(claude_spawn("Ticket: a T-1", self.root)))

    def test_a_project_with_two_source_repositories_steps_aside_when_either_has_its_own_guard_whatever_the_order(self):
        self.give_tracker_toml(self.repo)  # its own guard installed
        self.own_repository(self.other, self.ticket("T-1", "[status: new]"))  # its own guard not installed
        self.project("p")
        rows = [f"| p (main) | `{self.repo}` |", f"| p (source) | `{self.other}` |"]
        for order in (rows, rows[::-1]):
            with self.subTest(first=order[0]):
                self.write("local-paths.md", "| Item | Path |\n|---|---|\n" + "\n".join(order) + "\n")
                self.assertAllowed(self.guard(claude_spawn("Ticket: p T-1", self.root), start=self.repo))

    def test_refusals_of_two_repositories_carry_each_name(self):
        self.project("p", self.merged("T-1", branch="dev"))
        self.own_repository(self.repo, self.merged("T-7"))
        reason = self.assertDenied(self.guard(bash_event(
            f"git -C {self.repo} merge a; git -C {self.other} merge b", self.elsewhere)), "T-1", "T-7")
        self.assertTrue(reason.startswith("ws guard ("), reason)
        self.assertIn("\nown guard (", reason)

    def test_spawn_in_a_repository_with_its_own_config_passes(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.give_tracker_toml(self.repo)
        os.makedirs(os.path.join(self.repo, "src"))
        for cwd in (self.repo, os.path.join(self.repo, "src")):
            self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", cwd), start=self.repo))

    def test_a_session_started_in_a_subfolder_of_a_guarded_checkout_does_not_step_aside(self):
        # where Claude Code loads project settings from in a subfolder is not known: judged, possibly twice
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"), self.merged("T-7"))
        install_guard(self.repo)
        sub = os.path.join(self.repo, "src")
        os.makedirs(sub)
        for event in (claude_spawn("Ticket: T-1", sub), bash_event("git merge topic", sub)):
            self.assertAllowed(self.guard(event, start=self.repo))
            self.assertDenied(self.guard(event, start=sub), "Thomas")

    def test_spawn_without_give_tracker_toml_is_judged_as_before(self):
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: T-1", self.repo)), "T-1")

    def test_merge_in_a_repository_with_its_own_config_passes_also_via_cd_and_git_c(self):
        self.project("p", self.merged("T-1"))
        self.give_tracker_toml(self.repo)
        self.assertAllowed(self.guard(bash_event("git merge topic", self.repo), start=self.repo))
        self.assertAllowed(self.guard(bash_event(f"cd {self.repo} && git merge topic", self.other), start=self.repo))
        self.assertAllowed(self.guard(bash_event(f"git -C {self.repo} merge topic", self.other), start=self.repo))

    def test_give_tracker_toml_does_not_hide_a_merge_in_another_repository_of_the_same_command(self):
        self.project("p", self.merged("T-1", branch="dev"))
        self.give_tracker_toml(self.repo)
        self.assertDenied(self.guard(bash_event(f"git -C {self.repo} merge a; git -C {self.other} merge b",
                                                self.elsewhere)), "T-1")

    def test_a_directory_that_cannot_be_resolved_is_still_refused(self):
        self.give_tracker_toml(self.repo)
        self.assertDenied(self.guard(bash_event("cd $SOMEWHERE && git merge topic", self.repo)), "cannot work out")

    def test_the_guards_own_repository_and_its_worktrees_are_not_stepped_aside(self):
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

    def test_merge_in_a_repository_with_its_own_config_passes_although_the_workspace_config_is_broken(self):
        self.give_tracker_toml(self.repo)
        write_file(self.root, "tracker.toml", "name = [broken\n")
        self.assertAllowed(self.guard(bash_event("git merge topic", self.repo), start=self.repo))

    def test_a_submodule_with_its_own_config_steps_aside(self):
        self.project("p", self.merged("T-1"))
        sub = os.path.join(self.repo, "sub")
        git(self.repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", self.other, "sub")
        self.give_tracker_toml(sub)
        self.assertAllowed(self.guard(bash_event("git merge topic", sub), start=sub))
        self.assertDenied(self.guard(bash_event("git merge topic", self.repo), start=sub), "T-1")

    def test_a_worktree_of_another_repository_with_its_own_config_steps_aside(self):
        self.project("p", self.merged("T-1", branch="dev"))
        self.give_tracker_toml(self.other)
        git(self.other, "add", "-A")
        git(self.other, "commit", "-q", "-m", "config")
        tree = os.path.join(self._tmp.name, "other-tree")
        git(self.other, "worktree", "add", "-q", "-b", "side", tree)
        self.assertAllowed(self.guard(bash_event("git merge topic", tree), start=tree))

    def test_a_symlinked_path_into_a_repository_with_its_own_config_steps_aside(self):
        self.project("p", self.merged("T-1"))
        self.give_tracker_toml(self.repo)
        link = os.path.join(self._tmp.name, "link")
        os.symlink(self.repo, link)
        self.assertAllowed(self.guard(bash_event("git merge topic", link), start=link))

    def test_an_empty_or_invalid_tracker_toml_does_not_step_aside(self):
        self.project("p", self.merged("T-1"), self.ticket("T-2", "[status: new]"))
        for text in ("", "name = [broken\n", 'name = "own"\n'):
            write_config(self.repo, text)
            self.assertDenied(self.guard(bash_event("git merge topic", self.repo)), "T-1")
            self.assertDenied(self.guard(claude_spawn("Ticket: T-2", self.repo)), "T-2")

    def test_a_submodule_belongs_to_its_superproject_with_a_valid_config(self):
        self.project("p", self.merged("T-1", branch="dev"))
        sub = os.path.join(self.repo, "sub")
        git(self.repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", self.other, "sub")
        self.assertDenied(self.guard(bash_event("git merge dev", sub)), "T-1")  # superproject has no config
        self.give_tracker_toml(self.repo)
        self.assertAllowed(self.guard(bash_event("git merge dev", sub), start=self.repo))
        write_config(self.repo, "")  # an invalid superproject config does not count
        self.assertDenied(self.guard(bash_event("git merge dev", sub)), "T-1")

    def test_a_submodule_of_the_guards_own_repository_is_judged(self):
        self.project("p", self.merged("T-1", branch="dev"))
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        git(self.root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", self.other, "sub")
        self.assertDenied(self.guard(bash_event("git merge dev", os.path.join(self.root, "sub"))), "T-1")

    def test_a_ticket_of_a_project_whose_source_repository_has_its_own_config_is_left_to_it(self):
        self.write("local-paths.md", f"| Item | Path |\n|---|---|\n| p (main) | `{self.repo}` |\n")
        self.project("p", self.ticket("T-1", "[status: new]"))
        self.project("q", self.ticket("T-2", "[status: new]"))
        self.assertDenied(self.guard(claude_spawn("Ticket: p T-1", self.root)), "T-1")
        self.give_tracker_toml(self.repo)
        self.assertAllowed(self.guard(claude_spawn("Ticket: p T-1", self.root), start=self.repo))
        self.assertDenied(self.guard(claude_spawn("Ticket: q T-2", self.root), start=self.repo), "T-2")
        self.assertDenied(self.guard(claude_spawn("Ticket: p T-1\nTicket: q T-2", self.root), start=self.repo), "T-2")

    # --- step aside only for the session's own checkout: Claude Code's CLAUDE_PROJECT_DIR ----------------------------

    def guarded_repository_with_worktree(self):
        """self.repo with its own config, an unready T-1 and T-7 merged on `side` but not reviewed, its own guard
        installed in the personal settings file (not committed); a fresh worktree of it on `side`, returned."""
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"), self.merged("T-7", branch="side"))
        install_guard(self.repo, ".claude/settings.local.json")
        git(self.repo, "add", "TASKS.md", "tracker.toml", "docs")
        git(self.repo, "commit", "-q", "-m", "tracker")
        tree = os.path.join(self._tmp.name, "repo-tree")
        git(self.repo, "worktree", "add", "-q", "-b", "side", tree)
        return tree

    def test_a_merge_in_a_guarded_checkout_from_a_session_in_a_fresh_worktree_is_judged(self):  # finding case a
        tree = self.guarded_repository_with_worktree()
        self.assertDenied(self.guard(bash_event(f"git -C {self.repo} merge side", tree), start=tree), "T-7", "Thomas")

    def test_a_merge_in_a_fresh_worktree_from_the_guarded_checkouts_session_is_left_to_its_guard(self):  # case b
        tree = self.guarded_repository_with_worktree()
        self.assertAllowed(self.guard(bash_event(f"git -C {tree} merge main", self.repo), start=self.repo))
        self.assertAllowed(self.guard(claude_spawn("Ticket: T-1", tree), start=self.repo))

    def test_a_project_ticket_from_a_workspace_session_is_judged_although_its_checkout_is_guarded(self):  # case c
        self.write("local-paths.md", f"| Item | Path |\n|---|---|\n| p (main) | `{self.repo}` |\n")
        self.project("p")
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"))
        install_guard(self.repo)
        self.assertDenied(self.guard(claude_spawn("Ticket: p T-1", self.root), start=self.root), "T-1", "Thomas")
        self.assertAllowed(self.guard(claude_spawn("Ticket: p T-1", self.root), start=self.repo))

    def test_a_session_of_another_repository_does_not_step_aside(self):
        self.own_repository(self.repo, self.merged("T-7"))
        install_guard(self.repo)
        self.give_tracker_toml(self.other)
        self.assertDenied(self.guard(bash_event("git merge topic", self.repo), start=self.other), "T-7")

    def test_without_the_sessions_start_folder_the_guard_never_steps_aside(self):
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"), self.merged("T-7"))
        self.install_both(self.repo)
        for event in (claude_spawn("Ticket: T-1", self.repo), bash_event("git merge topic", self.repo)):
            self.assertDenied(self.guard(event), "Thomas")

    def test_a_codex_session_never_steps_aside(self):
        self.own_repository(self.repo, self.ticket("T-1", "[status: new]"), self.merged("T-7"))
        self.install_both(self.repo)
        for event in (codex_spawn({"message": "Ticket: T-1"}, self.repo),
                      bash_event("git merge topic", self.repo, "codex")):
            for start in (None, self.repo):  # a start folder inherited by a Codex process does not count
                self.assertDenied(self.guard(event, start=start), "Thomas")

    # --- the session's tool from the install's `--tool` argument; inferred from the input without it -----------------

    def test_the_tool_argument_names_the_sessions_tool(self):
        self.own_repository(self.repo, self.merged("T-7"))
        install_guard(self.repo, ".claude/settings.json")
        claude_shape, codex_shape = bash_event("git merge topic", self.repo), bash_event("git merge topic", self.repo,
                                                                                          "codex")
        self.assertAllowed(self.guard(claude_shape, start=self.repo))  # no argument: inferred as Claude Code
        self.assertDenied(self.guard(codex_shape, start=self.repo), "T-7")  # no argument: inferred as Codex
        self.assertDenied(self.guard(claude_shape, start=self.repo, args=("--tool", "codex")), "T-7")
        self.assertAllowed(self.guard(codex_shape, start=self.repo, args=("--tool", "claude")))
        # an unknown tool counts as none: inferred from the input
        self.assertAllowed(self.guard(claude_shape, start=self.repo, args=("--tool", "vim")))
        self.assertDenied(self.guard(codex_shape, start=self.repo, args=("--tool", "vim")), "T-7")

    def test_non_string_command_passes(self):
        event = bash_event("x", self.repo)
        event["tool_input"] = {}
        self.assertAllowed(self.guard(event))


class TaskFileWriteGuardTest(GuardCase):
    """Task-file check: a shell command that writes a task file or its Done history is refused (T-173 retro)."""

    def assertWriteRefused(self, command):
        self.assertDenied(self.guard(bash_event(command, self.root)), "edit tool", "uncommitted", "task.py close",
                          "task.py stage")

    def test_task_script_commands_pass_even_when_their_text_names_a_task_file(self):
        for command in ('python3 scripts/tracker/task.py close W-1 "rewrote the cp step in TASKS.md"',
                        'python3 scripts/tracker/task.py close W-1 "x" --also W-2 "moved to TASKS_Done.md"',
                        'scripts/tracker/task.py stage W-1 && git commit -m "W-1: TASKS.md > Done"'):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.root)))

    def test_separators_inside_quotes_do_not_hide_a_write(self):
        for command in ("sed -i 's/a;b/c/' TASKS.md", "sed -i 's/a/&x/' TASKS.md", "sed -i 's/a|b/c/' TASKS.md",
                        "sed -i \"s/a/b\\n;c/\" projects/p/TASKS.md && sed -n '/W/p' TASKS.md",
                        "echo 'a;b' >> TASKS.md", "echo \"x|y\" >| TASKS_Done.md"):
            with self.subTest(command=command):
                self.assertWriteRefused(command)

    def test_substitutions_and_every_redirect_form_are_seen(self):
        for command in ("sed -i s/x/$(date)/ TASKS.md", "cp a.md $(pwd)/TASKS.md", "tee >(cat) TASKS.md",
                        "echo hi >& TASKS.md", "echo hi &> TASKS.md", "echo hi &>> projects/p/TASKS_Done.md",
                        "sed -i 's/a/b/' TASKS.md>/dev/null", "echo x > \"TASKS.md\"", "echo x 2>>TASKS.md",
                        "x=$(echo y > TASKS.md)"):
            with self.subTest(command=command):
                self.assertWriteRefused(command)

    def test_a_quoted_task_file_command_is_no_write(self):
        for command in ("echo 'sed -i s/a/b/ TASKS.md' > notes.md", "git commit -m 'TASKS.md; sed -i x TASKS.md'",
                        "git commit -m 'fix > TASKS.md'", "echo '>>' TASKS.md", "cat TASKS.md 2>&1 | head",
                        "grep x TASKS.md > /tmp/out.md", "wc -l < TASKS.md > /tmp/n.md"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.root)))

    def test_script_writing_a_task_file_is_refused(self):
        self.assertWriteRefused('python3 - <<\'EOF\'\nP = "projects/p/TASKS.md"\nopen(P, "w").write(text)\nEOF')
        self.assertWriteRefused("python3 -c 'import pathlib; pathlib.Path(\"TASKS.md\").write_text(\"\")'")

    # W-98: the measured refusals of docs/W-101_Cost_Benefit.md §3. A script is refused only when it names the task
    # file as a path of its own (a string literal that is a path ending in the name, or an interpreter argument) and
    # opens a file for writing; a mention inside longer text is data.
    def test_script_that_only_mentions_a_task_file_in_its_text_passes(self):
        for command in (
                "python3 - <<'EOF'\np = 'docs/reviews/W-95_Review.md'\ns = open(p).read()\n"
                "s = s.replace('Sorting: open', 'Sorted; see TASKS.md W-95')\nopen(p, 'w').write(s)\nEOF",
                "cd /x && python3 - <<'EOF'\n"
                "edits = [(\"docs/W-95_Grilling.md\", \"old\", \"names TASKS.md entries\")]\n"
                "for p, a, b in edits:\n    s = open(p).read().replace(a, b)\n    open(p, 'w').write(s)\nEOF",
                "python3 -c 'open(p, \"w\")'; grep -v TASKS.md f",
                "git diff TASKS.md > /tmp/x/full.patch && python3 - <<'EOF'\np = '/tmp/x/full.patch'\n"
                "t = open(p).read()\nopen(p, 'w').write(t.replace('T-85', 'T-85'))\nEOF",
                "python3 - <<'EOF'\np = 'tests/test_task.py'\ns = open(p).read()\n"
                "s = s.replace('HEAD', 'Done entries move to TASKS_Done.md, newest first')\nopen(p, 'w').write(s)\nEOF",
                "python3 - <<'EOF'\np = 'docs/T-86_Spec.md'\ns = open(p).read()\n"
                "s += '\\n## Tickets\\nCut into TASKS.md 2026-12-14.\\n'\nopen(p, 'w').write(s)\nEOF"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.root)))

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

    def test_a_task_file_outside_every_tracker_repository_passes(self):
        # W-98 R1.3: test fixtures in /tmp or a scratchpad are no task files of any repository.
        outside = os.path.join(self.elsewhere, "fixture")
        for command in (f"mkdir -p {outside} && cd {outside} && cat > TASKS.md <<'EOF'\n# Tasks\nEOF",
                        f"echo x >> {outside}/TASKS.md",
                        f"python3 - <<'EOF'\nopen('{outside}/TASKS.md', 'w').write('')\nEOF"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.root)))
        self.assertAllowed(self.guard(bash_event("cat > TASKS.md <<'EOF'\n# Tasks\nEOF", self.elsewhere)))

    def test_a_script_path_whose_target_the_guard_cannot_know_is_refused(self):
        # review P7, P8, S3: a relative literal or a fragment may be joined to any base, so only an absolute literal
        # below no tracker.toml is exempt.
        for command, cwd in (
                (f"cd {self.elsewhere} && python3 - <<'EOF'\np = 'TASKS.md'\nopen(p, 'w').write('')\nEOF", self.root),
                (f"python3 -c \"import os; open(os.path.join('{self.root}', 'TASKS.md'), 'w')\"", self.elsewhere),
                ("python3 - <<'EOF'\nimport os\nws = '/ws'\n"
                 "open(os.path.join(ws, 'projects/p/TASKS.md'), 'w')\nEOF", self.elsewhere),
                ("python3 - <<'EOF'\nroot = '.'\nopen(root + '/projects/p/TASKS.md', 'w')\nEOF", self.root)):
            with self.subTest(command=command):
                self.assertDenied(self.guard(bash_event(command, cwd)), "edit tool")

    def test_a_heredoc_body_belongs_to_its_own_command(self):
        # review P9: the text of a file written by `cat` is no part of the script that runs after it.
        command = "cat > /tmp/x.py <<'A'\np = 'TASKS.md'\nA\npython3 - <<'EOF'\nopen('/tmp/y', 'w').write('')\nEOF"
        self.assertAllowed(self.guard(bash_event(command, self.root)))

    def test_python_i_is_no_in_place_flag(self):
        # review S4
        self.assertWriteRefused("python3 -i -c \"open('TASKS.md', 'w')\"")

    def test_a_write_in_a_directory_the_guard_cannot_work_out_is_refused(self):
        # review S1, S2: a `cd` inside a subshell does not move the rest; `cd` options are no folder.
        for command in ('cd "$DIR" && echo x > TASKS.md', "cd - && sed -i 's/a/b/' TASKS.md",
                        "(cd /tmp) && echo x > TASKS.md", "(cd /tmp/x && make) && echo x >> TASKS.md"):
            with self.subTest(command=command):
                self.assertWriteRefused(command)
        self.assertDenied(self.guard(bash_event(f"cd -P {self.root} && echo x > TASKS.md", self.elsewhere)),
                          "edit tool")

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

    def test_reading_staging_and_other_files_pass(self):
        for command in ("grep -n W-1 TASKS.md", "sed -n 1,5p TASKS.md", "cat TASKS.md | head > /tmp/x",
                        "git show HEAD:TASKS.md > /tmp/head.md", "git add TASKS.md", "sed -i 's/a/b/' README.md",
                        "echo x >> notes.md", 'python3 - <<\'EOF\'\nP = "TASKS.md"\n'
                        'blob = run("git", "show", "HEAD:" + P)\nrun("git", "hash-object", "-w", "--stdin")\nEOF',
                        "git restore --staged TASKS.md", 'git commit -m "Close W-1 in TASKS.md > Done"',
                        'git add TASKS.md && python3 -c "import sys; sys.stdout.write(1)"',
                        "cat > docs/how.md <<'E'\nRun: echo x > TASKS.md, then sed -i on TASKS.md\nE",
                        "git log -p -- TASKS.md"):
            with self.subTest(command=command):
                self.assertAllowed(self.guard(bash_event(command, self.root)))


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
        self.assertAllowed(self.guard(bash_event("python3 scripts/tracker/task.py stage W-1 2>&1", self.root)))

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
