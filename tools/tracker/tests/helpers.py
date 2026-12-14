"""Helpers shared by the tracker test modules (test_check_tasks.py, test_compare.py, test_guard.py, test_install.py,
test_install_offered.py, test_installed_guard.py, test_grilling.py, test_pre_commit.py, test_single_file_layout.py,
test_task.py, test_task_sync.py, test_task_writes.py)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

# W-86: a run with GIT_DIR or GIT_INDEX_FILE set (a git hook, a linked worktree) would make every test repository
# the real one; clear every GIT_* variable before any test runs git.
for _key in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[_key]

TRACKER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TRACKER)
import hookfiles  # noqa: E402
CHECK = os.path.join(TRACKER, "check_tasks.py")
GUARD = os.path.join(TRACKER, "guard.py")

# The workspace layout: a root TASKS.md with W- IDs and one TASKS.md per project with T- IDs, one decider.
WORKSPACE_CONFIG = """\
name = "ws"
deciders = ["Andreas"]
local_paths = "local-paths.md"

[[tasks]]
path = "TASKS.md"
prefix = "W-"

[[tasks]]
path = "projects/*/TASKS.md"
prefix = "T-"
"""


def git(repo, *args, check=True):
    """Run `git -C repo <args>` with a test identity; the completed process (text output). Raises on a non-zero exit
    unless `check` is False."""
    return subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          capture_output=True, text=True, check=check)


def write_file(root, rel, text):
    """Write `text` to `root/rel`, creating folders; returns the path."""
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def write_config(root, text=WORKSPACE_CONFIG):
    """Write the repository's `tracker.toml` (default: the workspace layout); returns the path."""
    return write_file(root, "tracker.toml", text)


def add_tracker(repo, folder):
    """Check out a new orphan branch `tracker` of the repository `repo` in the linked worktree `folder` (W-107);
    returns `folder`. It starts empty: tests write the task files they need into it."""
    git(repo, "worktree", "add", "-q", "--orphan", "-b", "tracker", folder)
    return folder


def guard_process(root, raw, start=None, args=()):
    """guard.py `--root root <args>` run on the hook input text `raw`; the completed process (text output). `start`
    is the folder a Claude Code session started in (`CLAUDE_PROJECT_DIR`); None: the variable is not set, also when
    the tests themselves run in such a session."""
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    if start is not None:
        env["CLAUDE_PROJECT_DIR"] = start
    return subprocess.run([sys.executable, GUARD, "--root", root, *args], capture_output=True, text=True,
                          input=raw, env=env, timeout=30)


def run_guard(root, event, start=None, args=()):
    """The stdout of guard.py (see guard_process) for the hook input `event`: the deny JSON, or "" when it passes."""
    return guard_process(root, json.dumps(event), start, args).stdout


def run_check(root, *args):
    """Run check_tasks.py on `root` with extra arguments; the completed process (text output)."""
    return subprocess.run([sys.executable, CHECK, "--root", root, *args], capture_output=True, text=True)


def grilled_spec(status, owner, record):
    """The smallest spec the commit gate passes (W-95): `Grilling sources:` naming `record`, the `status` line and
    Andreas's scenarios owned by `owner`. The format itself is tested in test_grilling.py."""
    return (f"Grilling sources: `{record}`\n\n{status}\n\n## Andreas's scenarios\n\nOwned by: {owner}\n\n"
            "- A case.\n")


def grilling_record(ticket):
    """A grilling record with one point, traced to `ticket` (pairs with grilled_spec)."""
    return ("# Grilling\n\n- **R1.1** (scope) One point.\n\n## Answer trace\n\n"
            "| Point | Andreas's words | Landed in | Spec sentence |\n| --- | --- | --- | --- |\n"
            f"| R1.1 | One point. | ticket {ticket} | |\n")


def tasks(*open_lines):
    """A TASKS.md text with the given entries under Open."""
    return ("# Tasks\n\n## In progress\n\n## Blocked\n\n## Open\n" + "".join(line + "\n" for line in open_lines)
            + "\n## Done\n")


def claude_spawn(prompt, cwd, tool="Agent"):
    """Claude Code PreToolUse input for the Agent tool."""
    return {"session_id": "s1", "transcript_path": "/tmp/t.jsonl", "cwd": cwd, "permission_mode": "default",
            "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": {"description": "Implement", "prompt": prompt, "subagent_type": "general-purpose"}}


def codex_spawn(tool_input, cwd):
    """Codex PreToolUse input for spawn_agent; its argument names are undocumented, so tests vary them."""
    return {"session_id": "s1", "transcript_path": None, "cwd": cwd, "hook_event_name": "PreToolUse",
            "model": "gpt-5", "turn_id": "t1", "tool_name": "spawn_agent", "tool_use_id": "c1",
            "tool_input": tool_input}


FOLDER = "scripts/tracker"   # where InstallFixture vendors the tracker folder


class InstallFixture(unittest.TestCase):
    """A temporary git repository that holds a copy of the tracker folder, and runs its `install.py`.

    The throwaway HOME lies beside the repository, so nothing outside it can be touched and the repository's
    `git status` shows only what the installer wrote. Subclasses add the tests."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = os.path.realpath(self._tmp.name)
        self.root = os.path.join(base, "repo")
        self.home = os.path.join(base, "home")
        os.makedirs(self.root)
        os.makedirs(self.home)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "t@example.invalid")
        git(self.root, "config", "user.name", "t")
        write_config(self.root)
        self.vendor(FOLDER)

    def vendor(self, folder):
        shutil.copytree(TRACKER, os.path.join(self.root, folder), ignore=shutil.ignore_patterns("tests", "__pycache__"))
        self.folder = folder

    def install(self, target=None, checkout=None):
        """Run the `install.py` of `checkout` (default: the repository) on `target` (default: the repository)."""
        env = {**os.environ, "HOME": self.home, "PYTHONDONTWRITEBYTECODE": "1"}
        script = os.path.join(checkout or self.root, self.folder, "install.py")
        return subprocess.run([sys.executable, script, target or self.root], capture_output=True, text=True, env=env)

    def path(self, rel):
        return os.path.join(self.root, rel)

    def read(self, rel):
        with open(self.path(rel), encoding="utf-8") as f:
            return f.read()


GUARD_COMMAND = f'python3 "{hookfiles.TOP}/{FOLDER}/guard.py"'  # the guard command of an install before `--tool`


def install_guard(repo, settings=".claude/settings.json"):
    """The guard entry the install writes, in `repo`'s Claude Code settings file or Codex config, written by the
    install's own writer (hookfiles), so a format change shows in the guard tests."""
    tool = hookfiles.CODEX if settings.endswith(".toml") else hookfiles.CLAUDE
    hookfiles.upsert_file(tool, os.path.join(repo, settings), [
        ("PreToolUse", hookfiles.MATCHERS["guard"][tool], hookfiles.GUARD_MARKER, hookfiles.guard_command(FOLDER, tool),
         "tracker hook")])
