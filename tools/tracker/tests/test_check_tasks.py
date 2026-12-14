"""Tests for check_tasks.py (full mode) and the shared parser tasklib.py.

Each test builds a throw-away workspace in a temp folder and runs check-tasks on it through its command line.
Run from the tracker folder: python3 -m unittest discover -s tests
"""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import TRACKER, add_tracker, git, run_check, write_config, write_file  # noqa: E402
if TRACKER not in sys.path:
    sys.path.insert(0, TRACKER)
import tasklib  # noqa: E402

GRILLED = "Status: grilled (docs/Design.md, Andreas 2026-11-30)\n"
# The workspace layout as a Config, for parsing text without a repository on disk.
CONFIG = tasklib.Config("/ws", "ws", ("Andreas",), (tasklib.TaskFileRow("TASKS.md", "W-"),
                                                    tasklib.TaskFileRow("projects/*/TASKS.md", "T-")))


class Workspace:
    def __init__(self, root):
        self.root = root
        write_config(root)

    def write(self, rel, text):
        return write_file(self.root, rel, textwrap.dedent(text).lstrip("\n") if text.startswith("\n") else text)

    def tasks(self, rel, open_=(), done=(), in_progress=(), blocked=()):
        def block(lines):
            return "".join(line + "\n" for line in lines)
        self.write(rel, "# Tasks\n\n## In progress\n" + block(in_progress) + "## Blocked\n" + block(blocked)
                   + "\n## Open\n" + block(open_) + "\n## Done\n" + block(done))

    def check(self):
        r = run_check(self.root)
        return r.returncode, r.stdout, r.stderr


class CheckTasksTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Workspace(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def assertProblem(self, out, where, *words):
        lines = [l for l in out.splitlines() if l.startswith(where + ":")]
        self.assertTrue(any(all(w in l for w in words) for l in lines),
                        f"expected a problem at {where} with {words}; got:\n{out}")

    def test_clean_workspace_is_silent_and_exits_zero(self):
        self.ws.tasks("TASKS.md", open_=["- [ ] W-2 Plain task"], done=["- [x] W-1 Old — done 2026-11-01 — ok"])
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 Plain task"])
        self.assertEqual(self.ws.check(), (0, "", ""))

    def test_duplicate_id_in_one_file_is_an_error_at_the_second_entry(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 First", "- [ ] T-2 Other", "- [ ] T-1 Overwritten"])
        code, out, _ = self.ws.check()
        self.assertEqual(code, 0)
        self.assertProblem(out, "projects/p/TASKS.md:9", "error", "T-1", "duplicate")
        self.assertNotIn("TASKS.md:7:", out)

    def test_same_id_in_different_files_is_fine(self):
        self.ws.tasks("projects/a/TASKS.md", open_=["- [ ] T-1 A"])
        self.ws.tasks("projects/b/TASKS.md", open_=["- [ ] T-1 B"])
        self.assertEqual(self.ws.check()[1], "")

    def test_id_in_tasks_done_and_tasks_is_a_duplicate(self):
        self.ws.tasks("projects/p/TASKS.md", done=["- [x] T-1 Moved — done 2026-11-01 — ok"])
        self.ws.write("projects/p/TASKS_Done.md", "# Done history\n\n- [x] T-1 Moved — done 2026-11-01 — ok\n")
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:9", "error", "T-1", "duplicate", "TASKS_Done.md")

    def test_tasks_done_content_is_not_checked(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-3 Open"])
        self.ws.write("projects/p/TASKS_Done.md",
                      "# Done history\n\n- [ ] T-1 " + "a" * 400 + "\n- [x] T-2 x\n- [x] T-2 y\n")
        self.assertEqual(self.ws.check()[1], "")

    def test_more_than_ten_done_entries_is_an_error_at_the_eleventh(self):
        done = [f"- [x] T-{n} Done {n} — done 2026-11-01 — ok" for n in range(1, 12)]
        self.ws.tasks("projects/p/TASKS.md", done=done)
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:19", "error", "11 Done entries", "TASKS_Done.md")
        self.assertEqual(len(out.splitlines()), 1)

    def test_ten_done_entries_are_fine(self):
        done = [f"- [x] T-{n} Done {n} — done 2026-11-01 — ok" for n in range(1, 11)]
        self.ws.tasks("projects/p/TASKS.md", done=done)
        self.assertEqual(self.ws.check()[1], "")

    def test_entry_lines_over_300_characters_are_errors_including_indented_lines(self):
        title = "- [ ] T-1 " + "a" * 290          # exactly 300
        nxt = "  Next: " + "b" * 293                 # 301
        self.ws.tasks("projects/p/TASKS.md", open_=[title, nxt, "- [ ] T-2 " + "c" * 291])
        out = self.ws.check()[1]
        self.assertNotIn("TASKS.md:7:", out)
        self.assertProblem(out, "projects/p/TASKS.md:8", "error", "301 characters")
        self.assertProblem(out, "projects/p/TASKS.md:9", "error", "301 characters")

    def test_checked_entry_outside_done_is_an_error(self):
        self.ws.tasks("TASKS.md", open_=["- [x] W-3 Finished but left in Open"],
                      done=["- [x] W-1 Fine — done 2026-11-01 — ok"])
        out = self.ws.check()[1]
        self.assertProblem(out, "TASKS.md:7", "error", "[x]", "Done")
        self.assertEqual(len(out.splitlines()), 1)

    def ticket(self, n, marker, extra=""):
        """A ticket entry of project p whose ticket doc names the grilled spec docs/S.md."""
        self.ws.write(f"projects/p/docs/t/T-{n}.md", f"# T-{n}\n\nSpec: `docs/S.md`. Parent: T-9.\n")
        self.ws.write("projects/p/docs/S.md", "# Spec\n\n" + GRILLED)
        return f"- [ ] T-{n} Ticket {marker}{extra} (`docs/t/T-{n}.md`)"

    def test_every_status_word_with_its_evidence_passes(self):
        self.ws.tasks("projects/p/TASKS.md", open_=[
            self.ticket(1, "[status: new]"),
            self.ticket(2, "[status: ready]"),
            self.ticket(3, "[status: merged 91101c3 feature/t-1-x 2026-11-30]"),
            self.ticket(4, "[status: reviewed `docs/reviews/T-4_Review.md` 91101c3 2026-11-30]"),
            self.ticket(5, "[status: reviewed docs/reviews/T-5_Review.md 91101c3d4e5f 2026-11-30]"),
            self.ticket(6, "[status: accepted Andreas 91101c3 2026-11-30]"),
        ])
        self.assertEqual(self.ws.check()[1], "")

    def test_reviewed_and_accepted_markers_expose_their_commit(self):
        tf = tasklib.parse_tasks("TASKS.md", config=CONFIG, text=(
            "## Open\n- [ ] W-1 A [status: reviewed docs/R.md 91101c3 2026-11-30]\n"
            "- [ ] W-2 B [status: accepted Andreas abcdef0123 2026-11-30]\n"
            "- [ ] W-3 C [status: merged 91101c3 feat 2026-11-30]\n"
            "## Done\n- [x] W-4 D [status: reviewed docs/R.md 2026-11-30]\n"))
        self.assertEqual([e.status.commit for e in tf.entries], ["91101c3", "abcdef0123", None, None])

    def test_reviewed_or_accepted_without_a_commit_outside_done_is_an_error_naming_the_shape(self):
        self.ws.tasks("projects/p/TASKS.md", in_progress=[self.ticket(1, "[status: accepted Andreas 2026-11-30]")],
                      open_=[self.ticket(2, "[status: reviewed docs/R.md 2026-11-30]")])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:4", "error", "T-1",
                           "[status: accepted Andreas <commit> <date>]")
        self.assertProblem(out, "projects/p/TASKS.md:8", "error", "T-2",
                           "[status: reviewed <review doc> <commit> <date>]")

    def test_reviewed_or_accepted_without_a_commit_in_done_is_not_checked(self):
        self.ws.tasks("projects/p/TASKS.md", done=[
            "- [x] T-1 A \u2014 done 2026-11-30 [status: accepted Andreas 2026-11-30]",
            "- [x] T-2 B \u2014 done 2026-11-30 [status: reviewed docs/R.md 2026-11-30]"])
        code, out, _ = self.ws.check()
        self.assertEqual(code, 0)
        self.assertNotIn("error", out)

    def test_unknown_status_word_is_an_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=[self.ticket(1, "[status: done]")])
        self.assertProblem(self.ws.check()[1], "projects/p/TASKS.md:7", "error", "unknown status", "done")

    def test_wrong_evidence_shape_is_an_error(self):
        bad = ["[status: new 2026-11-30]", "[status: ready now]", "[status: merged 91101c3 2026-11-30]",
               "[status: merged xyz feature/a 2026-11-30]", "[status: merged 91101c3 feature/a 2026-13-01]",
               "[status: reviewed 2026-11-30]", "[status: accepted 2026-11-30]",
               "[status: accepted Bob 2026-11-30]", "[status: reviewed docs/R.md xyz 2026-11-30]",
               "[status: accepted Andreas 91101c3 feat 2026-11-30]"]
        self.ws.tasks("projects/p/TASKS.md", open_=[self.ticket(i + 1, m) for i, m in enumerate(bad)])
        out = self.ws.check()[1]
        for i in range(len(bad)):
            self.assertProblem(out, f"projects/p/TASKS.md:{7 + i}", "error", "evidence")

    def test_more_than_one_status_marker_is_an_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=[self.ticket(1, "[status: new] [status: ready]")])
        self.assertProblem(self.ws.check()[1], "projects/p/TASKS.md:7", "error", "one status marker")

    def test_status_written_without_status_prefix_is_an_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 A [ready-for-agent] (`docs/t/T-1.md`)",
                                                    "- [ ] T-2 B [merged 91101c3 2026-11-30, Opus; waiting]"])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:7", "error", "[status: ready]")
        self.assertProblem(out, "projects/p/TASKS.md:8", "error", "[status: merged")

    def test_other_brackets_and_markers_in_backticks_are_ignored(self):
        self.ws.tasks("TASKS.md",
                      open_=["- [ ] W-2 [wayfinder:grilling] Uses `[status: bogus]` and `[ready-for-agent]`"])
        self.assertEqual(self.ws.check()[1], "")

    def test_link_text_is_not_a_marker_and_status_words_ignore_case(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 See [Accepted plan](a.md) and [new ideas](b.md)",
                                                    "- [ ] T-2 Ticket [status: New]"])
        self.assertEqual(self.ws.check()[1], "")

    def test_problems_come_out_in_line_order(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 A [ready-for-agent]", "  Next: " + "b" * 300])
        out = self.ws.check()[1].splitlines()
        self.assertEqual([l.split(":")[1] for l in out], ["7", "8"])

    def test_override_needs_andreas_date_and_words(self):
        self.ws.tasks("projects/p/TASKS.md", open_=[
            self.ticket(1, "[status: new]", ' [override: Andreas 2026-11-30 "spawn it anyway"]'),
            self.ticket(2, "[status: new]", " [override: Andreas 2026-11-30]"),
            self.ticket(3, "[status: new]", ' [override: 2026-11-30 "go"]'),
            self.ticket(4, "[status: new]", ' [override: Andreas "go"]'),
            self.ticket(5, "[status: new]", ' [override: Claude 2026-11-30 "go"]'),
            "- [ ] T-6 Plain task [override: Andreas 2026-11-30 \"\"]",
        ])
        out = self.ws.check()[1]
        self.assertNotIn("TASKS.md:7:", out)
        for line in range(8, 13):
            self.assertProblem(out, f"projects/p/TASKS.md:{line}", "error", "override")

    def test_ticket_whose_spec_is_a_confirmed_diagnosis_passes_silently(self):
        # W-104: a /diagnosing-bugs fix names its diagnosis doc; Andreas's confirmation passes it like a grilling.
        self.ws.write("projects/p/docs/T-1_Diagnosis.md",
                      "# T-1 Diagnosis\n\nStatus: diagnosed (TASKS.md T-1, Andreas 2026-12-14)\n")
        self.ws.tasks("projects/p/TASKS.md", open_=[
            "- [ ] T-1 Fix [status: accepted Andreas 91101c3 2026-12-14] (spec `docs/T-1_Diagnosis.md`)"])
        self.assertEqual(self.ws.check(), (0, "", ""))

    def test_diagnosis_without_decider_and_date_is_not_grilled_and_names_both_ways(self):
        self.ws.write("projects/p/docs/T-1_Diagnosis.md", "# T-1 Diagnosis\n\nStatus: diagnosed\n")
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 Fix [status: ready] (spec `docs/T-1_Diagnosis.md`)"])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:7", "warning", "not grilled", "evidence missing",
                           "`Status: grilled (<where>, Andreas <YYYY-MM-DD>)`",
                           "`Status: diagnosed (<where>, Andreas <YYYY-MM-DD>)`")

    def test_override_drops_the_spec_warning(self):
        # W-104 R1.7: Andreas chose to pass the gate; the checker no longer repeats it.
        self.ws.tasks("projects/p/TASKS.md", done=[
            '- [x] T-1 Fix [status: accepted Andreas 91101c3 2026-12-14] [override: Andreas 2026-12-14 "bug fix"]'
            " — done 2026-12-14 — ok"])
        self.assertEqual(self.ws.check(), (0, "", ""))

    def test_ready_or_later_ticket_with_spec_awaiting_review_is_a_warning(self):
        lines = [self.ticket(1, "[status: ready]"), self.ticket(2, "[status: merged 91101c3 f/a 2026-11-30]"),
                 self.ticket(3, "[status: new]")]
        self.ws.write("projects/p/docs/S.md", "# Spec\n\nStatus: ready-for-agent (2026-11-28).\n")
        self.ws.tasks("projects/p/TASKS.md", open_=lines)
        code, out, _ = self.ws.check()
        self.assertEqual(code, 0)
        self.assertProblem(out, "projects/p/TASKS.md:7", "warning", "docs/S.md", "not grilled")
        self.assertProblem(out, "projects/p/TASKS.md:8", "warning", "not grilled")
        self.assertNotIn("TASKS.md:9:", out)
        self.assertNotIn("error", out)

    def test_group_specs_reports_one_line_per_spec_with_the_ticket_count(self):
        lines = [self.ticket(1, "[status: ready]"), self.ticket(2, "[status: merged 91101c3 f/a 2026-11-30]"),
                 self.ticket(3, "[status: ready]"), "- [ ] T-9 Dup", "- [ ] T-9 Dup"]
        self.ws.write("projects/p/docs/S.md", "# Spec\n\nStatus: ready-for-agent (2026-11-28).\n")
        self.ws.tasks("projects/p/TASKS.md", open_=lines)
        out = run_check(self.ws.root, "--group-specs").stdout
        spec_lines = [l for l in out.splitlines() if "docs/S.md" in l]
        self.assertEqual(len(spec_lines), 1, out)
        self.assertIn("3 tickets (T-1, T-2, T-3)", spec_lines[0])
        self.assertIn("duplicate ID T-9", out)  # other problems stay as they are
        self.assertIn("T-2", run_check(self.ws.root).stdout)  # the default output stays complete

    def test_warnings_mode_reports_every_problem_as_a_warning(self):
        self.ws.tasks("projects/p/TASKS.md",
                      open_=["- [ ] T-9 Dup", "- [ ] T-9 Dup", "- [ ] T-8 Wait Blocked by: T-77"])
        r = run_check(self.ws.root, "--group-specs", "--warnings")
        self.assertEqual(r.returncode, 0)
        self.assertProblem(r.stdout, "projects/p/TASKS.md", "warning", "duplicate ID T-9")
        self.assertProblem(r.stdout, "projects/p/TASKS.md", "warning", "T-77, which does not exist")
        self.assertNotIn("error", r.stdout)
        self.assertIn(": error: ", run_check(self.ws.root).stdout)  # the default full check keeps its errors

    def test_spec_named_as_parent_in_the_ticket_doc_or_in_the_entry_is_found(self):
        self.ws.write("projects/p/docs/t/T-1.md", "# T-1\n\nParent: T-9 (`docs/S.md`); plan `docs/P.md`.\n")
        self.ws.write("projects/p/docs/S.md", "# Spec\n\nStatus: specced\n")
        self.ws.write("projects/p/docs/S2.md", "# Spec\n\nStatus: ticketed — grilled (docs/D.md, Andreas 2026-11-30)\n")
        self.ws.tasks("projects/p/TASKS.md", open_=[
            "- [ ] T-1 Parent link [status: ready] (`docs/t/T-1.md`)",
            "- [ ] T-2 Direct link [status: ready], spec `docs/S2.md`",
        ])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:7", "warning", "docs/S.md", "not grilled")
        self.assertNotIn("TASKS.md:8:", out)

    def test_ready_ticket_without_a_spec_is_a_warning(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 No spec [status: ready]",
                                                    "- [ ] T-2 Missing doc [status: ready] (`docs/t/T-2.md`)"])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:7", "warning", "no spec")
        self.assertProblem(out, "projects/p/TASKS.md:8", "warning", "no spec")

    def test_spec_problems_name_the_form_that_passes(self):
        self.ws.write("projects/p/docs/S.md", "# Spec\n\nStatus: grilled (rounds 1–6, Andreas 2026-12-09 and 2026-12-10)\n")
        self.ws.write("projects/p/docs/S2.md", "# Spec\n\nStatus: draft\n")
        self.ws.tasks("projects/p/TASKS.md", open_=[
            "- [ ] T-1 Evidence off [status: ready], spec `docs/S.md`",
            "- [ ] T-2 Draft [status: ready], spec `docs/S2.md`",
            "- [ ] T-3 None [status: ready]",
        ])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:7", "warning", "not grilled", "evidence missing",
                           "`Status: grilled (<where>, Andreas <YYYY-MM-DD>)`")
        self.assertProblem(out, "projects/p/TASKS.md:8", "warning", "not grilled", "(Status: draft)",
                           "`Status: grilled (<where>, Andreas <YYYY-MM-DD>)`")
        self.assertProblem(out, "projects/p/TASKS.md:9", "warning", "no spec", "(spec `docs/<file>.md`)")

    def test_every_spec_word_with_its_evidence_passes(self):  # W-112
        self.ws.tasks("projects/p/TASKS.md", open_=[
            "- [ ] T-1 S [spec: new]",
            "- [ ] T-2 S [spec: grilled (docs/G.md, Andreas 2026-12-14)]",
            "- [ ] T-3 S [spec: specced — grilled (docs/G.md, Andreas 2026-12-14)]",
            "- [ ] T-4 S [spec: ticketed — grilled (`docs/G.md`, Andreas 2026-12-14)]",
            "- [ ] T-5 S [spec: diagnosed (docs/D.md, Andreas 2026-12-14)]",
            "- [ ] T-6 Ticket [status: ready]\n  Spec: T-4",
        ])
        self.assertEqual(self.ws.check()[1], "")

    def test_a_bad_spec_marker_is_an_error_naming_the_shape(self):  # W-112
        self.ws.tasks("projects/p/TASKS.md", open_=[
            "- [ ] T-1 S [spec: draft]",
            "- [ ] T-2 S [spec: grilled]",
            "- [ ] T-3 S [spec: ticketed — grilled (docs/G.md, Bob 2026-12-14)]",
            "- [ ] T-4 S [spec: new] [spec: grilled (docs/G.md, Andreas 2026-12-14)]",
        ])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:7", "error", "T-1", "unknown spec word 'draft'")
        self.assertProblem(out, "projects/p/TASKS.md:8", "error", "T-2",
                           "[spec: grilled (<where>, Andreas <YYYY-MM-DD>)]")
        self.assertProblem(out, "projects/p/TASKS.md:9", "error", "T-3",
                           "[spec: ticketed — grilled (<where>, Andreas <YYYY-MM-DD>)]")
        self.assertProblem(out, "projects/p/TASKS.md:10", "error", "T-4", "one spec marker")

    def test_a_ready_ticket_whose_spec_entry_is_not_grilled_is_a_warning_and_no_document_is_read(self):  # W-112
        self.ws.write("projects/p/docs/S.md", "# Spec\n\n" + GRILLED)
        self.ws.tasks("projects/p/TASKS.md", open_=[
            "- [ ] T-1 S [spec: new] (`docs/S.md`)",
            "- [ ] T-2 Ticket [status: ready], spec `docs/S.md`\n  Spec: T-1",
            "- [ ] T-3 Ticket [status: ready]\n  Spec: T-9",
        ])
        code, out, _ = self.ws.check()
        self.assertEqual(code, 0)
        self.assertProblem(out, "projects/p/TASKS.md:8", "warning", "T-2", "spec entry T-1 is not grilled")
        self.assertProblem(out, "projects/p/TASKS.md:10", "warning", "T-3", "spec entry T-9 not found")

    def test_both_route_values_are_valid(self):
        self.ws.tasks("projects/p/TASKS.md", in_progress=[
            "- [ ] T-1 A [status: new] [route: /implement-spec]",
            "- [ ] T-2 B [status: new] [route: /implement]"])
        self.assertEqual(self.ws.check(), (0, "", ""))
        self.assertEqual(run_check(self.ws.root, "--warnings").stdout, "")

    def test_unknown_route_value_is_an_error_naming_both_forms(self):
        self.ws.tasks("projects/p/TASKS.md", in_progress=[
            "- [ ] T-1 A [status: new] [route: /grill]", "- [ ] T-2 B [status: new] [route: ]"])
        out = self.ws.check()[1]
        for line in (4, 5):
            self.assertProblem(out, f"projects/p/TASKS.md:{line}", "error", "route",
                               "[route: /implement-spec]", "[route: /implement]")

    def test_in_progress_status_entry_without_route_is_a_warning_only(self):
        self.ws.tasks("projects/p/TASKS.md", in_progress=["- [ ] T-1 A [status: new]"],
                      open_=["- [ ] T-2 B [status: new]"])
        code, out, _ = self.ws.check()
        self.assertEqual(code, 0)
        self.assertProblem(out, "projects/p/TASKS.md:4", "warning", "T-1", "route")
        self.assertNotIn("TASKS.md:8:", out)  # open entries are not claimed yet
        self.assertEqual(run_check(self.ws.root, "--pre-commit").returncode, 0)

    def test_invalid_route_on_in_progress_status_entry_gets_only_the_error(self):
        self.ws.tasks("projects/p/TASKS.md", in_progress=["- [ ] T-1 A [status: new] [route: /grill]"])
        out = self.ws.check()[1]
        self.assertProblem(out, "projects/p/TASKS.md:4", "error", "unknown route")
        self.assertNotIn("no route marker", out)

    def test_backticked_route_value_is_accepted(self):
        self.ws.tasks("projects/p/TASKS.md", in_progress=["- [ ] T-1 A [status: new] [route: `/implement`]"])
        self.assertEqual(self.ws.check(), (0, "", ""))
        self.assertEqual(run_check(self.ws.root, "--warnings").stdout, "")

    def test_plain_task_and_spec_tracker_in_progress_get_no_route_warning(self):
        self.ws.tasks("projects/p/TASKS.md", in_progress=["- [ ] T-1 Plain", "- [ ] T-2 Tracker spec `docs/S.md`"])
        self.assertEqual(self.ws.check(), (0, "", ""))


class TrackerFolderTest(unittest.TestCase):
    """W-109: with a worktree on branch `tracker`, full mode and the session-start check read the task files of that
    folder (shown relative to the checkout); specs are read in the checkout. Pre-commit stays on the checkout."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = os.path.realpath(self._tmp.name)
        self.ws = Workspace(os.path.join(base, "ws"))
        self.ws.tasks("TASKS.md", open_=["- [ ] W-1 Plain task", "- [ ] W-1 Duplicate in the checkout"])
        git(self.ws.root, "init", "-q", "-b", "main")
        git(self.ws.root, "add", "-A")
        git(self.ws.root, "commit", "-q", "-m", "init")
        self.tracker = Workspace(add_tracker(self.ws.root, os.path.join(base, "ws-tracker")))
        self.tree = os.path.join(base, "ws-side")
        git(self.ws.root, "worktree", "add", "-q", "-b", "side", self.tree)

    def test_full_mode_checks_the_trackers_task_files_only(self):
        self.tracker.tasks("TASKS.md", open_=["- [ ] W-2 Plain", "- [ ] W-2 Again"])
        for root in (self.ws.root, self.tree):
            with self.subTest(root=root):
                out = run_check(root).stdout
                self.assertIn("../ws-tracker/TASKS.md:", out)
                self.assertIn("duplicate ID W-2", out)
                self.assertNotIn("W-1", out)

    def test_session_start_reads_the_spec_in_the_checkout(self):
        self.tracker.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 A [status: ready] (spec `docs/S.md`)"])
        self.ws.write("projects/p/docs/S.md", "# Spec\n\nStatus: draft\n")
        self.tracker.write("projects/p/docs/S.md", "# Spec\n\n" + GRILLED)
        out = run_check(self.ws.root, "--group-specs", "--warnings").stdout
        self.assertIn("../ws-tracker/projects/p/TASKS.md:", out)
        self.assertIn("warning: ", out)
        self.assertIn("not grilled", out)
        self.ws.write("projects/p/docs/S.md", "# Spec\n\n" + GRILLED)
        self.assertEqual(run_check(self.ws.root, "--group-specs", "--warnings").stdout, "")

    def test_a_clean_tracker_is_silent(self):
        self.tracker.tasks("TASKS.md", open_=["- [ ] W-2 Plain"])
        self.assertEqual(run_check(self.ws.root).stdout, "")

    def test_pre_commit_still_checks_the_staged_files_of_the_checkout(self):
        self.tracker.tasks("TASKS.md", open_=["- [ ] W-2 Plain", "- [ ] W-2 Again"])
        self.ws.tasks("TASKS.md", open_=["- [ ] W-1 Plain task", "- [ ] W-3 New"])
        git(self.ws.root, "add", "TASKS.md")
        r = run_check(self.ws.root, "--pre-commit")
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)


class ConfigTest(unittest.TestCase):
    """What comes from the repository's tracker.toml: task files, ID prefixes, deciders, where the root is."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Workspace(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_only_the_task_files_named_in_the_config_are_checked(self):
        write_config(self.ws.root, 'name = "x"\ndeciders = ["Andreas"]\n[[tasks]]\npath = "TASKS.md"\nprefix = "W-"\n')
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 One", "- [ ] T-1 Again"])
        self.assertEqual(self.ws.check(), (0, "", ""))
        self.ws.tasks("TASKS.md", open_=["- [ ] W-1 One", "- [ ] W-1 Again"])
        self.assertIn("TASKS.md:8: error: duplicate ID W-1", self.ws.check()[1])

    def test_ids_carry_the_prefixes_of_the_config(self):
        write_config(self.ws.root, 'name = "x"\ndeciders = ["Andreas"]\n[[tasks]]\npath = "TASKS.md"\nprefix = "K-"\n')
        self.ws.tasks("TASKS.md", open_=["- [ ] K-1 One", "- [ ] K-1 Again", "- [ ] W-1 Not an ID", "- [ ] W-1 Same"])
        out = self.ws.check()[1]
        self.assertIn("duplicate ID K-1", out)
        self.assertNotIn("W-1", out)

    def test_accepted_and_override_take_the_deciders_of_the_config(self):
        write_config(self.ws.root, 'name = "x"\ndeciders = ["Thomas"]\n[[tasks]]\npath = "TASKS.md"\nprefix = "T-"\n')
        self.ws.write("docs/S.md", "# S\n\nStatus: grilled (docs/D.md, Thomas 2026-11-30)\n")
        self.ws.tasks("TASKS.md", open_=[
            "- [ ] T-1 A [status: accepted Thomas 91101c3 2026-11-30] spec `docs/S.md`",
            '- [ ] T-2 B [status: new] [override: Thomas 2026-11-30 "go"]',
            "- [ ] T-3 C [status: accepted Andreas 91101c3 2026-11-30] spec `docs/S.md`",
            '- [ ] T-4 D [status: new] [override: Andreas 2026-11-30 "go"]'])
        out = self.ws.check()[1]
        self.assertNotIn("TASKS.md:7:", out)
        self.assertNotIn("TASKS.md:8:", out)
        self.assertIn("TASKS.md:9: error: T-3: wrong evidence for 'accepted': "
                      "write [status: accepted Thomas <commit> <date>]", out)
        self.assertIn("TASKS.md:10: error: T-4: override must read [override: Thomas <date>", out)

    def test_a_missing_config_is_reported_and_fails(self):
        os.remove(os.path.join(self.ws.root, "tracker.toml"))
        self.ws.tasks("TASKS.md", open_=["- [ ] W-1 One"])
        code, out, err = self.ws.check()
        self.assertEqual((code, out), (2, ""))
        self.assertIn("tracker.toml", err)

    def test_without_root_the_checker_uses_the_nearest_folder_above_it_with_a_config(self):
        import shutil
        copy = os.path.join(self.ws.root, "tools", "tracker")
        shutil.copytree(TRACKER, copy, ignore=shutil.ignore_patterns("__pycache__", "tests"))
        self.ws.tasks("TASKS.md", open_=["- [ ] W-1 One", "- [ ] W-1 Again"])
        r = subprocess.run([sys.executable, os.path.join(copy, "check_tasks.py")], capture_output=True, text=True,
                           cwd=self._tmp.name)
        self.assertIn("TASKS.md:8: error: duplicate ID W-1", r.stdout)

    def test_find_config_takes_the_root_or_else_the_nearest_folder_above_start(self):
        below = os.path.join(self.ws.root, "a", "b")
        os.makedirs(below)
        self.assertEqual(tasklib.find_config(self.ws.root, "/").root, os.path.abspath(self.ws.root))
        self.assertEqual(tasklib.find_config(None, below).root, os.path.abspath(self.ws.root))
        os.remove(os.path.join(self.ws.root, "tracker.toml"))
        with self.assertRaisesRegex(tasklib.ConfigError, "no tracker.toml in a folder above .*b; pass --root"):
            tasklib.find_config(None, below)


class ParserInterfaceTest(unittest.TestCase):
    """The interface the guard and pre-commit mode build on."""

    def test_find_entry_and_its_spec(self):
        with tempfile.TemporaryDirectory() as root:
            ws = Workspace(root)
            ws.write("TASKS.md", "## Open\n- [ ] W-5 Thing [status: merged abc1234 w-47 2026-11-30]"
                                 ' [override: Andreas 2026-11-30 "go"] (`docs/t/W-5.md`)\n  Next: more\n')
            ws.write("docs/t/W-5.md", "# W-5\n\nSpec: `docs/S.md` (stories 1-2).\n")
            ws.write("docs/S.md", "# S\n\n" + GRILLED)
            found = tasklib.find_entry(root, "W-5")
            self.assertIsNotNone(found)
            tf, entry = found
            self.assertEqual(tf.path, os.path.join(root, "TASKS.md"))
            self.assertEqual((entry.id, entry.done, entry.section, entry.line), ("W-5", False, "Open", 2))
            self.assertEqual((entry.status.word, entry.status.evidence), ("merged", ["abc1234", "w-47", "2026-11-30"]))
            self.assertEqual((entry.override.date, entry.override.words), ("2026-11-30", "go"))
            self.assertEqual(len(entry.lines), 2)
            spec = tasklib.spec_for(tf, entry)
            self.assertEqual(spec.path, os.path.join(root, "docs", "S.md"))
            self.assertTrue(spec.passes_gate)
            self.assertIsNone(tasklib.find_entry(root, "W-99"))


    def test_spec_is_read_through_the_same_reader_as_the_entries(self):
        with tempfile.TemporaryDirectory() as root:
            ws = Workspace(root)
            ws.write("docs/S.md", "# S\n\nStatus: ready-for-agent (2026-11-28).\n")   # working tree: not grilled
            staged = {os.path.join(root, "docs", "t", "W-5.md"): "# W-5\n\nSpec: `docs/S.md`.\n",
                      os.path.join(root, "docs", "S.md"): "# S\n\n" + GRILLED}
            tf = tasklib.parse_tasks(os.path.join(root, "TASKS.md"),
                                     text="## Open\n- [ ] W-5 T [status: ready] (`docs/t/W-5.md`)\n",
                                     config=tasklib.load_config(root))
            spec = tasklib.spec_for(tf, tf.entries[0], read=staged.get)
            self.assertEqual((spec.path, spec.passes_gate), (os.path.join(root, "docs", "S.md"), True))
            self.assertEqual(tasklib.check_file(tf, read=staged.get), [])
            self.assertIsNone(tasklib.spec_for(tf, tf.entries[0]))   # the doc exists only in the reader

    def test_git_reader_reads_the_index_or_a_commit(self):
        with tempfile.TemporaryDirectory() as root:
            ws = Workspace(root)
            git(root, "init", "-q")
            git(root, "commit", "-q", "--allow-empty", "-m", "0")
            path = ws.write("docs/S.md", "committed\n")
            git(root, "add", "docs/S.md")
            git(root, "commit", "-q", "-m", "1")
            ws.write("docs/S.md", "staged\n")
            git(root, "add", "docs/S.md")
            ws.write("docs/S.md", "working tree\n")
            self.assertEqual(tasklib.git_reader(root)(path), "staged\n")
            self.assertEqual(tasklib.git_reader(root, "HEAD")(path), "committed\n")
            self.assertIsNone(tasklib.git_reader(root, "HEAD")(os.path.join(root, "docs", "nope.md")))


    def test_spec_status_is_the_status_word_and_its_grilled_evidence(self):
        docs = {"a.md": "# A\n\nStatus: ready-for-agent (2026-11-30). Source: `P.md` and more\n",
                "b.md": "Status: ticketed — grilled (docs/D.md, Andreas 2026-11-30). Tickets W-48–W-53 in `x`\n",
                "c.md": "# C\n"}
        a, b, c, d = (tasklib.spec_status(n, read=docs.get, config=CONFIG) for n in ("a.md", "b.md", "c.md", "d.md"))
        self.assertEqual((a.word, a.evidence, a.passes_gate, a.found), ("ready-for-agent", None, False, True))
        self.assertEqual((b.word, b.evidence, b.passes_gate), ("ticketed", "grilled (docs/D.md, Andreas 2026-11-30)", True))
        self.assertEqual((c.word, c.passes_gate, c.found), (None, False, True))
        self.assertEqual((d.word, d.passes_gate, d.found), (None, False, False))

    def test_missing_spec_file_is_reported_as_not_found(self):
        with tempfile.TemporaryDirectory() as root:
            ws = Workspace(root)
            ws.write("TASKS.md", "## Open\n- [ ] W-5 T [status: ready], spec `docs/Gone.md`\n")
            ws.write("docs/S.md", "# S\n\nStatus: ready-for-agent (2026-11-28). Source: x\n")
            ws.write("projects/p/TASKS.md", "## Open\n- [ ] T-1 T [status: ready], spec `../../docs/S.md`\n")
            out = Workspace(root).check()[1]
            self.assertIn("TASKS.md:2: warning: W-5: status 'ready' but spec file docs/Gone.md not found", out)
            self.assertIn("(Status: ready-for-agent); awaiting review", out)


    def test_legacy_markers_are_parsed_as_data_and_still_reported(self):
        tf = tasklib.parse_tasks("TASKS.md", text="## Open\n- [ ] T-1 A [ready-for-agent] (`docs/t/T-1.md`)\n"
                                 "- [ ] T-2 B [merged 91101c3 2026-11-30, Opus; waiting]\n- [ ] T-3 C\n"
                                 "- [ ] T-4 D [status: ready]\n", config=CONFIG)
        self.assertEqual([e.legacy for e in tf.entries], ["ready-for-agent", "merged", None, None])
        self.assertEqual([e.status for e in tf.entries[:3]], [None, None, None])
        self.assertTrue(tf.entries[0].issues and tf.entries[1].issues)


    def test_parsing_always_takes_a_config(self):
        with self.assertRaises(TypeError):
            tasklib.parse_tasks("TASKS.md", text="## Open\n- [ ] T-1 A\n")
        with self.assertRaises(TypeError):
            tasklib.spec_status("S.md", read={"S.md": GRILLED}.get)
        with self.assertRaises(TypeError):
            tasklib.rules()

    def test_every_status_word_has_its_shape_and_validator_in_the_rules(self):
        marker_rules = tasklib.rules(CONFIG)
        self.assertEqual(set(marker_rules.validators), set(tasklib.STATUS_ORDER))
        self.assertEqual(set(marker_rules.shapes), set(tasklib.STATUS_ORDER))
        self.assertTrue(marker_rules.validators["accepted"](["Andreas", "91101c3", "2026-11-30"]))
        self.assertFalse(marker_rules.validators["accepted"](["Thomas", "91101c3", "2026-11-30"]))

    def test_find_entry_is_scoped_to_a_project_and_refuses_ambiguity(self):
        with tempfile.TemporaryDirectory() as root:
            ws = Workspace(root)
            ws.write("TASKS.md", "## Open\n- [ ] W-5 Root\n")
            ws.write("projects/a/TASKS.md", "## Open\n- [ ] T-1 In a\n- [ ] T-2 Twice\n- [ ] T-2 Twice\n")
            ws.write("projects/b/TASKS.md", "## Open\n- [ ] T-1 In b\n- [ ] T-3 Only b\n- [ ] W-5 Stray\n")
            self.assertEqual(tasklib.find_entry(root, "T-1", project="b")[1].title, "In b")
            self.assertEqual(tasklib.find_entry(root, "T-3")[1].title, "Only b")
            self.assertIsNone(tasklib.find_entry(root, "T-3", project="a"))
            self.assertIsNone(tasklib.find_entry(root, "T-1", project="missing"))
            self.assertEqual(tasklib.find_entry(root, "W-5", project="b")[0].path, os.path.join(root, "TASKS.md"))
            with self.assertRaises(tasklib.AmbiguousEntry) as cm:
                tasklib.find_entry(root, "T-1")
            self.assertIn(os.path.join("projects", "b", "TASKS.md"), str(cm.exception))
            with self.assertRaises(tasklib.AmbiguousEntry):
                tasklib.find_entry(root, "T-2", project="a")


class BlockingEdgeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Workspace(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def errors(self):
        code, out, _ = self.ws.check()
        self.assertEqual(code, 0)
        return [l for l in out.splitlines() if ": error:" in l]

    def test_blocker_done_in_task_file_is_an_error_naming_blocker_state_and_way_forward(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-2 Next \u2014 Blocked by: T-1"],
                      done=["- [x] T-1 First \u2014 done 2026-11-01 \u2014 ok"])
        [line] = self.errors()
        self.assertTrue(line.startswith("projects/p/TASKS.md:7:"), line)
        for word in ("T-2", "T-1", "done", "remove T-1 from"):
            self.assertIn(word, line)

    def test_blocker_only_in_done_history_counts_as_done(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-2 Next \u2014 Blocked by: T-1"])
        self.ws.write("projects/p/TASKS_Done.md", "# Done\n\n- [x] T-1 First \u2014 done 2026-11-01 \u2014 ok\n")
        [line] = self.errors()
        self.assertIn("T-1", line)
        self.assertIn("TASKS_Done.md", line)

    def test_missing_blocker_is_an_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-2 Next \u2014 Blocked by: T-9"])
        [line] = self.errors()
        for word in ("T-9", "does not exist", "remove T-9"):
            self.assertIn(word, line)

    def test_each_stale_id_of_a_list_is_reported(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-3 Next \u2014 Blocked by: T-1, T-2, and T-4"],
                      done=["- [x] T-1 A \u2014 done 2026-11-01 \u2014 ok",
                            "- [x] T-4 D \u2014 done 2026-11-01 \u2014 ok"])
        errs = self.errors()
        self.assertEqual(len(errs), 3)
        for bid in ("T-1", "T-2", "T-4"):
            self.assertTrue(any(bid in l for l in errs), bid)

    def test_open_blocker_on_an_open_task_is_fine(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 First", "- [ ] T-2 Next \u2014 Blocked by: T-1"])
        self.assertEqual(self.ws.check(), (0, "", ""))

    def test_in_progress_task_with_open_blocker_is_an_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 First"],
                      in_progress=["- [ ] T-2 Next \u2014 started 2026-12-01 \u2014 Blocked by: T-1"])
        [line] = self.errors()
        for word in ("T-2", "In progress", "T-1", "open"):
            self.assertIn(word, line)

    REVIEWED = "[status: reviewed docs/reviews/T-1_Review.md abc1234 2026-12-01]"
    ACCEPTED = "[status: accepted Andreas abc1234 2026-12-01]"
    MERGED = "[status: merged abc1234 feature/t-1-x 2026-12-01]"
    CLAIMED = "- [ ] T-2 Next [status: ready] [route: /implement-spec] \u2014 started 2026-12-01 \u2014 Blocked by: T-1"

    def test_in_progress_spec_ticket_with_reviewed_or_accepted_blocker_is_fine(self):
        for marker in (self.REVIEWED, self.ACCEPTED):
            with self.subTest(marker=marker):
                self.ws.tasks("projects/p/TASKS.md", open_=[f"- [ ] T-1 First {marker}"], in_progress=[self.CLAIMED])
                self.assertEqual(self.errors(), [])

    def test_in_progress_spec_ticket_with_merged_blocker_is_an_error_naming_its_status(self):
        self.ws.tasks("projects/p/TASKS.md", open_=[f"- [ ] T-1 First {self.MERGED}"], in_progress=[self.CLAIMED])
        [line] = self.errors()
        for word in ("T-2", "In progress", "T-1", "'merged'", "reviewed"):
            self.assertIn(word, line)

    def test_in_progress_spec_ticket_with_plain_open_blocker_is_an_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-1 First"], in_progress=[self.CLAIMED])
        [line] = self.errors()
        for word in ("T-2", "T-1", "open"):
            self.assertIn(word, line)

    def test_in_progress_plain_task_with_reviewed_blocker_is_an_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=[f"- [ ] T-1 First {self.REVIEWED}"],
                      in_progress=["- [ ] T-2 Next \u2014 started 2026-12-01 \u2014 Blocked by: T-1"])
        [line] = self.errors()
        for word in ("T-2", "T-1", "'reviewed'", "plain task"):
            self.assertIn(word, line)

    def test_only_the_blocked_by_form_is_an_edge(self):
        self.ws.tasks("projects/p/TASKS.md",
                      open_=["- [ ] T-2 Next, waits for T-9 and X-7 in the other repo"])
        self.assertEqual(self.ws.check(), (0, "", ""))

    def test_every_item_of_a_list_must_be_an_id_of_this_file(self):
        for item in ("X-7", "`T-1`", "W60", "t-1", "T-1; T-2", "T-1 soon"):
            with self.subTest(item=item):
                self.ws.tasks("projects/p/TASKS.md",
                              open_=["- [ ] T-1 First", "- [ ] T-2 Next \u2014 Blocked by: " + item])
                [line] = self.errors()
                self.assertIn(":8:", line)
                self.assertIn("not an ID", line)

    def test_a_non_id_item_after_valid_ones_is_reported_by_name(self):
        self.ws.tasks("projects/p/TASKS.md",
                      open_=["- [ ] T-1 First", "- [ ] T-2 Next \u2014 Blocked by: T-1, `T-5`"])
        [line] = self.errors()
        self.assertIn("`T-5`", line)

    def test_a_task_blocked_by_itself_is_its_own_error(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-2 Next \u2014 Blocked by: T-2"])
        [line] = self.errors()
        for word in ("T-2", "itself", "remove T-2"):
            self.assertIn(word, line)

    def test_edge_on_a_continuation_line_counts(self):
        self.ws.tasks("projects/p/TASKS.md", open_=["- [ ] T-2 Next", "  Blocked by: T-9"])
        [line] = self.errors()
        self.assertIn(":8:", line)

    def test_done_entry_own_edge_is_not_checked(self):
        self.ws.tasks("projects/p/TASKS.md",
                      done=["- [x] T-2 B \u2014 done 2026-11-01 \u2014 ok \u2014 Blocked by: T-9"])
        self.assertEqual(self.ws.check(), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
