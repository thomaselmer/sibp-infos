"""Tests for grilling.py: a spec's grilling sources, its records and their answer traces (W-95).

S1: `grilling.check_spec` on a throw-away workspace. S2: `check_tasks.py --pre-commit` on a fixture repository.
S3: `check_tasks.py --warnings` (session start).
Run from the tracker folder: python3 -m unittest discover -s tests
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import TRACKER, git, run_check, tasks, write_config, write_file  # noqa: E402
if TRACKER not in sys.path:
    sys.path.insert(0, TRACKER)
import grilling  # noqa: E402
import tasklib  # noqa: E402

SPEC = "projects/p/docs/Thing_Spec.md"
RECORD = "projects/p/docs/T-5_Grilling.md"

SPEC_TEXT = """\
# Thing — spec

Grilling sources: `T-5_Grilling.md`
Other sources: the T-4 review in `TASKS.md`.

Status: grilled (docs/T-5_Grilling.md, Andreas 2026-12-14)

## Readers

A reader keeps every line it did not take.

## Andreas's scenarios

Owned by: T-7

- My October statement shows every booking.
"""

RECORD_TEXT = """\
# T-5 grilling

## Round 1

- Q1 Keep lines? Recommended: yes.
- Q2 Colours? Recommended: none.

Andreas's answer, verbatim:

> yes, and keep them all

Points:

- **R1.1** (readers) Keep every line not taken.
- **R1.2** (ui) No colours.
- **R1.2b** (later) Sort by date.

## Answer trace

| Point | Andreas's words | Landed in | Spec sentence |
| --- | --- | --- | --- |
| R1.1 | Keep every line not taken. | spec: Readers | A reader keeps every line it did not take. |
| R1.2 | No colours. | dropped: "no colours at all" | |
| R1.2b | Sort by date. | deferred to T-8 | |
"""


class GrillingFixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = os.path.realpath(self._tmp.name)
        write_config(self.root)
        write_file(self.root, "TASKS.md", tasks("- [ ] W-1 workspace"))
        write_file(self.root, "projects/p/TASKS.md", tasks("- [ ] T-5 grill", "- [ ] T-7 build"))
        write_file(self.root, "projects/p/TASKS_Done.md", "# Done\n\n- [x] T-8 sort — done 2026-12-01 — x\n")
        self.write(SPEC, SPEC_TEXT)
        self.write(RECORD, RECORD_TEXT)

    def write(self, rel, text):
        return write_file(self.root, rel, text)

    def replace(self, rel, old, new):
        path = os.path.join(self.root, rel)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn(old, text)
        self.write(rel, text.replace(old, new, 1))


class CheckSpecTest(GrillingFixture):
    def problems(self, rel=SPEC):
        config = tasklib.load_config(self.root)
        return grilling.check_spec(os.path.join(self.root, rel), tasklib.read_file, config)

    def assertOne(self, rel, *words):
        found = self.problems()
        hits = [p for p in found if os.path.relpath(p.path, self.root) == rel
                and all(w in p.message for w in words)]
        self.assertTrue(hits, f"expected a problem in {rel} with {words}; got {found}")
        self.assertTrue(all(p.severity == "error" for p in found))

    def test_a_spec_with_a_complete_record_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_relative_spec_path_finds_its_project(self):
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.root)
        config = tasklib.load_config(self.root)
        self.assertEqual(grilling.check_spec(SPEC, tasklib.read_file, config), [])

    def test_a_document_that_is_no_spec_is_not_checked(self):
        self.write("projects/p/docs/Notes.md", "# Notes\n\nStatus: draft\n")
        self.assertEqual(self.problems("projects/p/docs/Notes.md"), [])

    def test_a_confirmed_diagnosis_needs_no_grilling_sources(self):
        # W-104 R1.4: a /diagnosing-bugs diagnosis passes the gate without a grilling record.
        self.write("projects/p/docs/T-7_Diagnosis.md",
                   "# T-7 Diagnosis\n\nStatus: diagnosed (TASKS.md T-7, Andreas 2026-12-14)\n")
        self.assertEqual(self.problems("projects/p/docs/T-7_Diagnosis.md"), [])

    def test_a_spec_without_grilling_sources_is_refused(self):
        self.replace(SPEC, "Grilling sources: `T-5_Grilling.md`\n", "")
        self.assertOne(SPEC, "Grilling sources")

    def test_a_named_record_that_does_not_exist_is_refused(self):
        self.replace(SPEC, "`T-5_Grilling.md`", "`T-5_Grilling.md`, `Gone.md`")
        self.assertOne(SPEC, "Gone.md", "not found")

    def test_a_section_record_reads_only_its_section(self):
        self.write("projects/p/docs/Tickets.md", "# Tickets\n\n## T-4\n\nOther ticket, no points.\n\n"
                   + RECORD_TEXT.replace("# T-5 grilling", "## T-5").replace("\n## ", "\n### ")
                   + "\n## T-6\n\n- **R1.9** (x) outside the section, never traced.\n")
        self.replace(SPEC, "`T-5_Grilling.md`", "`Tickets.md#t-5`")
        self.assertEqual(self.problems(), [])

    def test_a_section_anchor_without_its_heading_is_refused(self):
        self.replace(SPEC, "`T-5_Grilling.md`", "`T-5_Grilling.md#round-9`")
        self.assertOne(SPEC, "#round-9", "no heading")

    def test_a_record_without_points_is_refused(self):
        self.write(RECORD, "# T-5 grilling\n\nWe talked.\n")
        self.assertOne(RECORD, "no points")

    def test_a_duplicate_point_id_is_refused(self):
        self.replace(RECORD, "- **R1.2b** (later)", "- **R1.2** (later)")
        self.assertOne(RECORD, "R1.2", "twice")

    def test_a_record_without_answer_trace_is_refused(self):
        self.replace(RECORD, "## Answer trace", "## Notes")
        self.assertOne(RECORD, "Answer trace")

    def test_a_point_without_a_trace_row_is_refused(self):
        self.replace(RECORD, "| R1.2b | Sort by date. | deferred to T-8 | |\n", "")
        self.assertOne(RECORD, "R1.2b", "no trace row")

    def test_a_point_with_two_trace_rows_is_refused(self):
        self.replace(RECORD, "| R1.2b | Sort by date. | deferred to T-8 | |\n",
                     "| R1.2b | Sort by date. | deferred to T-8 | |\n| R1.2b | Sort by date. | ticket T-7 | |\n")
        self.assertOne(RECORD, "R1.2b", "2 trace rows")

    def test_a_row_naming_an_unknown_point_is_refused(self):
        self.replace(RECORD, "| R1.2b | Sort by date. | deferred to T-8 | |\n",
                     "| R1.2b | Sort by date. | deferred to T-8 | |\n| R1.3 | Other. | ticket T-7 | |\n")
        self.assertOne(RECORD, "R1.3", "no such point")

    def test_words_that_differ_from_the_point_are_refused(self):
        self.replace(RECORD, "| R1.1 | Keep every line not taken. |", "| R1.1 | Keep some lines. |")
        self.assertOne(RECORD, "R1.1", "words")

    def test_a_spec_heading_that_does_not_exist_is_refused(self):
        self.replace(RECORD, "spec: Readers", "spec: Writers")
        self.assertOne(RECORD, "R1.1", "Writers", "no heading")

    def test_a_spec_sentence_that_is_not_in_the_spec_is_refused(self):
        self.replace(RECORD, "| A reader keeps every line it did not take. |", "| A reader keeps lines. |")
        self.assertOne(RECORD, "R1.1", "sentence")

    def test_a_spec_row_without_a_sentence_is_refused(self):
        self.replace(RECORD, "| A reader keeps every line it did not take. |", "| |")
        self.assertOne(RECORD, "R1.1", "sentence")

    def test_a_sentence_wrapped_over_lines_in_the_spec_passes(self):
        self.replace(SPEC, "A reader keeps every line it did not take.", "A reader keeps every\nline it did not take.")
        self.assertEqual(self.problems(), [])

    def test_a_heading_of_another_spec_that_lists_the_record_passes(self):
        self.write("projects/p/docs/Other_Spec.md", SPEC_TEXT.replace("## Readers", "## Writers")
                   .replace("A reader keeps", "A writer keeps"))
        self.replace(RECORD, "| R1.1 | Keep every line not taken. | spec: Readers | A reader keeps",
                     "| R1.1 | Keep every line not taken. | spec: Writers | A writer keeps")
        self.assertEqual(self.problems(), [])

    def test_a_sentence_under_another_heading_is_refused(self):
        self.replace(SPEC, "## Andreas's scenarios", "## Writers\n\nA writer keeps nothing.\n\n## Andreas's scenarios")
        self.replace(RECORD, "| A reader keeps every line it did not take. |", "| A writer keeps nothing. |")
        self.assertOne(RECORD, "R1.1", "sentence", "Readers")

    def test_a_citing_spec_in_another_folder_of_the_project_counts(self):
        self.write("projects/p/specs/Other_Spec.md", SPEC_TEXT.replace("## Readers", "## Writers")
                   .replace("A reader keeps", "A writer keeps")
                   .replace("`T-5_Grilling.md`", "`../docs/T-5_Grilling.md`"))
        self.replace(RECORD, "| R1.1 | Keep every line not taken. | spec: Readers | A reader keeps",
                     "| R1.1 | Keep every line not taken. | spec: Writers | A writer keeps")
        self.assertEqual(self.problems(), [])

    def test_a_trace_with_other_columns_is_refused(self):
        self.replace(RECORD, "| Point | Andreas's words | Landed in | Spec sentence |", "| Point | Landed in |")
        self.assertOne(RECORD, "Answer trace", "columns")

    def test_a_point_with_a_pipe_is_traced_with_an_escaped_pipe(self):
        self.replace(RECORD, "- **R1.2** (ui) No colours.", "- **R1.2** (ui) No `a|b` colours.")
        self.replace(RECORD, "| R1.2 | No colours. |", "| R1.2 | No `a\\|b` colours. |")
        self.assertEqual(self.problems(), [])

    def test_any_list_marker_is_a_scenario(self):
        for item in ("+ My October statement.", "2. My October statement."):
            with self.subTest(item=item):
                self.write(SPEC, SPEC_TEXT.replace("- My October statement shows every booking.", item))
                self.assertEqual(self.problems(), [])

    def test_a_landing_that_is_no_task_id_names_the_shape(self):
        self.replace(RECORD, "deferred to T-8", "deferred to T8")
        self.assertOne(RECORD, "R1.2b", "T8", "T-<n>")

    def test_an_unknown_ticket_is_refused_and_a_done_one_passes(self):
        self.replace(RECORD, "deferred to T-8", "deferred to T-99")
        self.assertOne(RECORD, "R1.2b", "T-99", "no task")

    def test_a_drop_without_andreas_s_words_is_refused(self):
        self.replace(RECORD, 'dropped: "no colours at all"', "dropped")
        self.assertOne(RECORD, "R1.2", "dropped")

    def test_an_unknown_landing_is_refused(self):
        self.replace(RECORD, "deferred to T-8", "later maybe")
        self.assertOne(RECORD, "R1.2b", "later maybe")

    def test_a_spec_without_andreas_s_scenarios_is_refused(self):
        self.replace(SPEC, "## Andreas's scenarios", "## Examples")
        self.assertOne(SPEC, "Andreas's scenarios")

    def test_scenarios_without_a_case_are_refused(self):
        self.replace(SPEC, "- My October statement shows every booking.\n", "Later.\n")
        self.assertOne(SPEC, "scenario", "case")

    def test_scenarios_without_one_owner_are_refused(self):
        self.replace(SPEC, "Owned by: T-7\n", "")
        self.assertOne(SPEC, "Owned by")

    def test_scenarios_with_two_owners_are_refused(self):
        self.replace(SPEC, "Owned by: T-7\n", "Owned by: T-7\nOwned by: T-5\n")
        self.assertOne(SPEC, "Owned by", "2")

    def test_scenarios_owned_by_an_unknown_ticket_are_refused(self):
        self.replace(SPEC, "Owned by: T-7", "Owned by: T-70")
        self.assertOne(SPEC, "T-70", "no task")


class PreCommitTest(GrillingFixture):
    """S2: the commit gate refuses a staged spec whose records do not hold (R3.10, R3.11)."""

    def setUp(self):
        super().setUp()
        git(self.root, "init", "-q")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")

    def commit_check(self, *paths):
        git(self.root, "add", *paths)
        return run_check(self.root, "--pre-commit")

    def test_a_staged_spec_whose_trace_fails_refuses_the_commit(self):
        self.replace(RECORD, "deferred to T-8", "deferred to T-99")
        self.replace(SPEC, "## Readers", "## Readers\n\nAmended.")
        r = self.commit_check(SPEC, RECORD)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(f"{RECORD}:", r.stdout)
        self.assertIn("T-99", r.stdout)

    def test_the_staged_record_is_judged_not_the_working_tree(self):
        self.replace(SPEC, "## Readers", "## Readers\n\nAmended.")
        git(self.root, "add", SPEC)
        self.replace(RECORD, "deferred to T-8", "deferred to T-99")   # unstaged
        self.assertEqual(run_check(self.root, "--pre-commit").returncode, 0)

    def test_a_staged_spec_that_holds_passes(self):
        self.replace(SPEC, "## Readers", "## Readers\n\nAmended.")
        r = self.commit_check(SPEC)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_an_untouched_spec_is_not_checked(self):
        self.write("projects/p/docs/Old_Spec.md", "# Old\n\nStatus: grilled (x, Andreas 2026-01-01)\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "--no-verify", "-m", "old spec")
        self.write("projects/p/docs/Note.md", "# Note\n")
        self.assertEqual(self.commit_check("projects/p/docs/Note.md").returncode, 0)

    def test_an_amended_spec_without_sources_refuses_the_commit(self):
        self.replace(SPEC, "Grilling sources: `T-5_Grilling.md`\n", "")
        r = self.commit_check(SPEC)
        self.assertEqual(r.returncode, 1)
        self.assertIn("Grilling sources", r.stdout)


class SessionStartTest(GrillingFixture):
    """S3: session start warns only for specs that already have a `Grilling sources:` line (R7.26)."""

    def setUp(self):
        super().setUp()
        git(self.root, "init", "-q")
        git(self.root, "add", "-A")

    def test_a_failing_spec_with_sources_is_a_warning(self):
        self.replace(RECORD, "deferred to T-8", "deferred to T-99")
        r = run_check(self.root, "--group-specs", "--warnings")
        self.assertEqual(r.returncode, 0)
        self.assertIn(f"{RECORD}:", r.stdout)
        self.assertIn("warning: R1.2b", r.stdout)

    def test_a_spec_without_sources_stays_silent(self):
        self.replace(SPEC, "Grilling sources: `T-5_Grilling.md`\n", "")
        self.replace(RECORD, "deferred to T-8", "deferred to T-99")
        self.assertEqual(run_check(self.root, "--group-specs", "--warnings").stdout, "")

    def test_a_holding_spec_is_silent(self):
        self.assertEqual(run_check(self.root, "--group-specs", "--warnings").stdout, "")


if __name__ == "__main__":
    unittest.main()
