"""Tests for `compare.py`: a vendored copy against a temporary workspace repository (no network).

Run from the tracker folder: python3 -m unittest discover -s tests
"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import TRACKER, add_tracker, git, write_file  # noqa: E402

COMPARE = os.path.join(TRACKER, "compare.py")
RULES = "## Issue tracker\n\nrule one\n\n## Other\n\nunrelated\n"
REAL_HEADING = "Issue tracker = `TASKS.md`"  # the shape of the real heading in docs/agents.md: backticks inside


def source_md(commit, kept=(), section="Issue tracker", rules_rows=True, origin="tools/t", rules_commit=None):
    kept_lines = "".join(f"- `{k}` — on purpose\n" for k in kept)
    rules = f"| Rules | `docs/rules.md` |\n| Rules section | `{section}` |\n" if rules_rows else ""
    rules += f"| Rules commit | `{rules_commit}` |\n" if rules_commit else ""
    return (f"# Source\n\n| Field | Value |\n|---|---|\n| Origin | `{origin}` |\n| Commit | `{commit}` |\n"
            f"{rules}\n## Kept differences\n\n{kept_lines}")


class Fixture:
    def __init__(self, tmp):
        self.ws = os.path.join(tmp, "ws")
        self.copy = os.path.join(tmp, "repo", "copy")
        os.makedirs(self.ws)
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        for rel, text in (("tools/t/a.py", "a\n"), ("tools/t/sub/b.py", "b\n"), ("docs/rules.md", RULES)):
            write_file(self.ws, rel, text)
        self.commit("first")
        self.sha = self.git("rev-parse", "HEAD").stdout.strip()
        for rel, text in (("a.py", "a\n"), ("sub/b.py", "b\n")):
            write_file(self.copy, rel, text)
        self.write_source(self.sha)

    def git(self, *args):
        return git(self.ws, *args)

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)

    def write_source(self, commit, **options):
        write_file(self.copy, "SOURCE.md", source_md(commit, **options))

    def compare(self, workspace=None):
        return subprocess.run([sys.executable, COMPARE, workspace or self.ws, self.copy],
                              capture_output=True, text=True)

    def lines(self, workspace=None):
        result = self.compare(workspace)
        return result.returncode, result.stdout.splitlines()


class CompareTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.f = Fixture(tmp.name)

    def assert_cannot_run(self, reason_part=""):
        code, lines = self.f.lines()
        self.assertEqual(code, 1)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("compare: cannot run: "), lines[0])
        self.assertIn(reason_part, lines[0])

    def test_silent_when_equal(self):
        self.assertEqual(self.f.lines(), (0, []))

    def test_copy_changed_missing_and_extra(self):
        write_file(self.f.copy, "a.py", "changed\n")
        os.remove(os.path.join(self.f.copy, "sub", "b.py"))
        write_file(self.f.copy, "new.py", "x\n")
        code, lines = self.f.lines()
        self.assertEqual(code, 0)
        self.assertEqual(lines, ["copy differs: a.py (changed)", "copy differs: new.py (extra)",
                                 "copy differs: sub/b.py (missing)"])

    def test_workspace_changed_since_commit(self):
        write_file(self.f.ws, "tools/t/a.py", "newer\n")
        self.f.commit("second")
        self.assertEqual(self.f.lines(), (0, [f"workspace changed since {self.f.sha[:8]}: a.py"]))

    def test_rules_section_changed(self):
        write_file(self.f.ws, "docs/rules.md", RULES.replace("rule one", "rule two"))
        self.f.commit("second")
        self.assertEqual(self.f.lines(),
                         (0, [f"rules changed since {self.f.sha[:8]}: docs/rules.md (Issue tracker)"]))

    def test_rules_section_with_backticks_in_its_heading(self):
        real = f"## {REAL_HEADING}\n\nrule one\n\n## Other\n\nx\n"
        write_file(self.f.ws, "docs/rules.md", real)
        self.f.commit("second")
        self.f.write_source(self.f.git("rev-parse", "HEAD").stdout.strip(), section=REAL_HEADING)
        self.assertEqual(self.f.lines(), (0, []))
        write_file(self.f.ws, "docs/rules.md", real.replace("rule one", "rule two"))
        self.f.commit("third")
        code, lines = self.f.lines()
        self.assertEqual(len(lines), 1)
        self.assertIn(f"docs/rules.md ({REAL_HEADING})", lines[0])

    def test_rules_section_of_any_heading_level_runs_to_the_next_heading_of_its_level_or_higher(self):
        rules = "# Top\n\n### Issue tracker\n\nrule one\n\n#### Detail\n\nfine print\n\n### Other\n\nx\n"
        write_file(self.f.ws, "docs/rules.md", rules)
        self.f.commit("second")
        self.f.write_source(self.f.git("rev-parse", "HEAD").stdout.strip())
        self.assertEqual(self.f.lines(), (0, []))
        write_file(self.f.ws, "docs/rules.md", rules.replace("x\n", "y\n"))  # after the next `###`: outside
        self.f.commit("third")
        self.assertEqual(self.f.lines(), (0, []))
        write_file(self.f.ws, "docs/rules.md", rules.replace("fine print", "finer print"))  # under `####`: inside
        self.f.commit("fourth")
        self.assertEqual(self.f.lines(), (0, [f"rules changed since {self.f.git('rev-parse', 'HEAD~2').stdout[:8]}: "
                                              "docs/rules.md (Issue tracker)"]))

    def test_other_section_change_is_not_reported(self):
        write_file(self.f.ws, "docs/rules.md", RULES.replace("unrelated", "different"))
        self.f.commit("second")
        self.assertEqual(self.f.lines(), (0, []))

    def test_kept_difference_silences_only_copy_differs(self):
        write_file(self.f.copy, "a.py", "changed\n")
        write_file(self.f.ws, "tools/t/sub/b.py", "newer\n")
        self.f.commit("second")
        self.f.write_source(self.f.sha, kept=["a.py", "sub/b.py"])
        self.assertEqual(self.f.lines(),
                         (0, [f"workspace changed since {self.f.sha[:8]}: sub/b.py"]))

    def test_kept_path_still_reports_a_workspace_change(self):
        write_file(self.f.ws, "tools/t/a.py", "newer\n")
        self.f.commit("second")
        self.f.write_source(self.f.sha, kept=["a.py"])
        self.assertEqual(self.f.lines(), (0, [f"workspace changed since {self.f.sha[:8]}: a.py"]))

    def test_kept_rules_file_still_reports_the_rules_line(self):
        write_file(self.f.ws, "docs/rules.md", RULES.replace("rule one", "rule two"))
        self.f.commit("second")
        self.f.write_source(self.f.sha, kept=["docs/rules.md"])
        code, lines = self.f.lines()
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 1)
        self.assertIn("rules changed since", lines[0])

    def test_cannot_run_without_source_md(self):
        os.remove(os.path.join(self.f.copy, "SOURCE.md"))
        self.assert_cannot_run("SOURCE.md")

    def test_cannot_run_with_unreadable_source_md(self):
        with open(os.path.join(self.f.copy, "SOURCE.md"), "wb") as f:
            f.write(b"\xff\xfe not utf-8 \x80")
        self.assert_cannot_run("SOURCE.md")

    def test_cannot_run_with_unknown_commit(self):
        self.f.write_source("0" * 40)
        self.assert_cannot_run()

    def test_cannot_run_when_the_commit_is_no_full_hash(self):
        for name in ("HEAD", "master", "main", "HEAD~0"):
            with self.subTest(name):
                self.f.write_source(name)
                self.assert_cannot_run("commit")

    def test_cannot_run_without_the_copy_folder(self):
        result = subprocess.run([sys.executable, COMPARE, self.f.ws, self.f.copy + "-missing"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(result.stdout.splitlines()), 1)

    def test_cannot_run_when_the_rules_file_is_missing(self):
        self.f.git("rm", "-q", "docs/rules.md")
        self.f.commit("second")
        self.assert_cannot_run("docs/rules.md")

    def test_cannot_run_when_the_rules_section_is_missing(self):
        self.f.write_source(self.f.sha, section="No such heading")
        self.assert_cannot_run("No such heading")

    def test_cannot_run_without_rules_fields_in_source_md(self):
        self.f.write_source(self.f.sha, rules_rows=False)
        self.assert_cannot_run("Rules")

    def test_usage_error_exits_2(self):
        result = subprocess.run([sys.executable, COMPARE], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)

    def test_workspace_below_the_git_top_level(self):
        write_file(self.f.ws, "tools/t/a.py", "newer\n")
        self.f.commit("second")
        below = os.path.join(self.f.ws, "docs")
        self.assertEqual(self.f.lines(below), (0, [f"workspace changed since {self.f.sha[:8]}: a.py"]))

    def test_symlinks_are_compared_like_git_does(self):
        write_file(self.f.ws, "tools/t/real/x.py", "x\n")
        os.symlink("real", os.path.join(self.f.ws, "tools/t/dirlink"))
        os.symlink("a.py", os.path.join(self.f.ws, "tools/t/filelink"))
        self.f.commit("second")
        sha = self.f.git("rev-parse", "HEAD").stdout.strip()
        write_file(self.f.copy, "real/x.py", "x\n")
        os.symlink("real", os.path.join(self.f.copy, "dirlink"))
        os.symlink("a.py", os.path.join(self.f.copy, "filelink"))
        self.f.write_source(sha)
        self.assertEqual(self.f.lines(), (0, []))
        os.remove(os.path.join(self.f.copy, "filelink"))
        write_file(self.f.copy, "filelink", "a\n")  # a file with the target's content is not the link
        self.assertEqual(self.f.lines(), (0, ["copy differs: filelink (changed)"]))

    def test_source_md_in_the_workspace_origin_is_not_a_difference(self):
        write_file(self.f.ws, "tools/t/SOURCE.md", "# upstream source file\n")
        self.f.commit("second")
        self.f.write_source(self.f.git("rev-parse", "HEAD").stdout.strip())
        write_file(self.f.ws, "tools/t/SOURCE.md", "# changed\n")
        self.f.commit("third")
        self.assertEqual(self.f.lines(), (0, []))

    def test_changes_nothing(self):
        write_file(self.f.copy, "a.py", "changed\n")
        before = self.f.git("status", "--porcelain").stdout
        self.f.compare()
        self.assertEqual(self.f.git("status", "--porcelain").stdout, before)
        with open(os.path.join(self.f.copy, "a.py")) as f:
            self.assertEqual(f.read(), "changed\n")


class TrackerBranchTest(unittest.TestCase):
    """The workspace keeps the origin folder on its `tracker` branch, checked out in a tracker folder, and the rules
    file on its working branch (W-114): the copy is compared with the tracker branch, the rules with the checkout."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.f = Fixture(os.path.realpath(tmp.name))
        self.f.git("rm", "-q", "-r", "tools")
        self.f.commit("tooling moved to the tracker branch")
        self.tracker = add_tracker(self.f.ws, self.f.ws + "-tracker")
        for rel, text in (("tools/t/a.py", "a\n"), ("tools/t/sub/b.py", "b\n")):
            write_file(self.tracker, rel, text)
        self.sha = self.commit_tracker("tooling")
        self.rules_sha = self.f.git("rev-parse", "HEAD").stdout.strip()
        self.f.write_source(self.sha, rules_commit=self.rules_sha)

    def commit_tracker(self, msg):
        git(self.tracker, "add", "-A")
        git(self.tracker, "commit", "-q", "-m", msg)
        return git(self.tracker, "rev-parse", "HEAD").stdout.strip()

    def test_silent_when_the_copy_equals_the_tracker_branch(self):
        self.assertEqual(self.f.lines(), (0, []))

    def test_copy_differs_from_the_tracker_branch(self):
        write_file(self.f.copy, "a.py", "changed\n")
        self.assertEqual(self.f.lines(), (0, ["copy differs: a.py (changed)"]))

    def test_workspace_changed_on_the_tracker_branch(self):
        write_file(self.tracker, "tools/t/a.py", "newer\n")
        self.commit_tracker("second")
        self.assertEqual(self.f.lines(), (0, [f"workspace changed since {self.sha[:8]}: a.py"]))

    def test_rules_changed_on_the_working_branch(self):
        write_file(self.f.ws, "docs/rules.md", RULES.replace("rule one", "rule two"))
        self.f.commit("second")
        self.assertEqual(self.f.lines(),
                         (0, [f"rules changed since {self.rules_sha[:8]}: docs/rules.md (Issue tracker)"]))

    def test_without_a_rules_commit_the_rules_file_is_not_found_at_the_tracker_commit(self):
        self.f.write_source(self.sha)
        code, lines = self.f.lines()
        self.assertEqual(code, 1)
        self.assertIn("rules file 'docs/rules.md' not found", lines[0])
        self.assertIn("Rules commit", lines[0])

    def test_cannot_run_with_an_unknown_rules_commit(self):
        self.f.write_source(self.sha, rules_commit="0" * 40)
        code, lines = self.f.lines()
        self.assertEqual(code, 1)
        self.assertTrue(lines[0].startswith("compare: cannot run: "), lines)


if __name__ == "__main__":
    unittest.main()
