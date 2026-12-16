#!/usr/bin/env python3
"""Install the tracker tooling into a git repository that holds this folder.

Usage: install.py <repository>
The mode is `install_mode` in the repository's `tracker.toml`: "committed" (default) or "offered".
Committed mode writes (idempotent, other entries are kept):
    .claude/settings.json   PreToolUse guard (Agent|Workflow|Bash|Edit|Write|NotebookEdit) and SessionStart check
                            (`--group-specs --warnings`)
    .codex/config.toml      the same two hooks for Codex
    .githooks/pre-commit    the pre-commit check (a hook it did not write is left alone, with a message)
and sets `core.hooksPath` to `.githooks` for this clone, unless it is set to something else or the clone already
runs a pre-commit hook in its git folder (setting it would switch that hook off; the command says what to merge).
Offered mode writes only personal or git-ignored files and leaves `core.hooksPath` alone:
    .claude/settings.local.json   the Claude Code hooks (personal settings file)
    .codex/config.toml            the Codex hooks
    <git common dir>/hooks/pre-commit   the pre-commit check, shared by every worktree of the clone
    <git common dir>/info/exclude gets the two settings files unless git already ignores them (nothing is
                                  duplicated); never committed and shared by every worktree, so `git status` stays
                                  clean
Codex runs a new or changed hook only after it is trusted once in `/hooks`; the command prints that step.
Committed hook commands name this folder relative to the session's repository (`CLAUDE_PROJECT_DIR`, else the
shell's repository, its superproject first), so the committed files work in every clone; offered ones name its
absolute path. Neither follows a command that moved the shell to another folder. Every hook first runs the copy in
the repository's tracker folder (its worktree on branch `tracker`, W-114) with `--root <repository>`, when that
folder holds the script; a hook whose script is found in neither place says so on stderr and lets the call through.
This folder must lie inside the repository or its tracker folder (a fresh clone installs from there). The guard's
command names the tool of its settings file (`--tool claude` or `--tool codex`), which the guard ignores (W-125); an
entry of an older install without it is replaced, not duplicated.
Exit codes: 0 done (also when the pre-commit hook was left alone); 1 could not install, nothing written for a
settings file that cannot be read; 2 wrong usage.
"""
import os
import re
import sys

import tasklib
from hookfiles import (CLAUDE, CLAUDE_PERSONAL_FILE, CLAUDE_SHARED_FILE, CODEX, CODEX_CONFIG_FILE, GUARD_MARKER,
                       MATCHERS, TOP, Failure, guard_command, install_marker, install_pre_commit, read, run_if_present,
                       updated_text, write_if_changed)

HERE = os.path.dirname(os.path.realpath(__file__))
HOOKS_DIR = ".githooks"
PRE_COMMIT_FILE = f"{HOOKS_DIR}/pre-commit"
# Characters that would end or inject into the quoted folder path of a hook command (shell or TOML).
UNSAFE = r"['\"`$\\\x00-\x1f]"


# Marks of what this command wrote; they do not name the folder, so a moved folder replaces its own entries.
COMMENT = "tracker hook (install.py)"
PRE_COMMIT_MARK = "# tracker pre-commit hook (install.py)"


def top_level(repository):
    r = tasklib.git(repository, "rev-parse", "--show-toplevel", text=True) if os.path.isdir(repository) else None
    if r is None or r.returncode != 0:
        raise Failure(f"{repository} is not a git repository")
    return os.path.realpath(r.stdout.strip())


def folder_in(top):
    """This folder's path from `top`, or from the repository's tracker folder when it lies there: the branch `tracker`
    keeps the tooling at its working-branch path, and the hooks look there first (W-116)."""
    tracker = tasklib.tracker_folder(top)
    base = os.path.realpath(tracker) if tracker and is_within(HERE, os.path.realpath(tracker)) else top
    rel = os.path.relpath(HERE, base).replace(os.sep, "/")
    if rel == ".." or rel.startswith("../"):
        raise Failure(f"the tracker folder {HERE} must lie inside the repository {top} or its tracker folder; copy "
                      f"it there first")
    refuse_unsafe(rel, "tracker folder path", "folder")
    return rel


def is_within(path, folder):
    return path == folder or path.startswith(folder + os.sep)


def refuse_unsafe(path, what, thing):
    """Refuses a <path> written into the hook commands that holds a character which would break them."""
    bad = sorted(set(re.findall(UNSAFE, path)))
    if bad:
        raise Failure(f"the {what} '{path}' contains the character(s) {' '.join(bad)}, which would break the hook "
                      f"commands; move the {thing} to a path without them")


def default_pre_commit(top):
    """The pre-commit hook git runs while `core.hooksPath` is unset (also in a linked worktree)."""
    hooks = tasklib.git(top, "rev-parse", "--git-path", "hooks", text=True).stdout.strip()
    return os.path.join(top, hooks, "pre-commit")


def common_git_path(top, *rel):
    """`rel` inside the clone's common git folder, shared by every worktree of the clone."""
    r = tasklib.git(top, "rev-parse", "--git-common-dir", text=True)
    if r.returncode != 0:
        raise Failure(f"could not find the git folder of {top}")
    return os.path.join(top, r.stdout.strip(), *rel)


def common_pre_commit(top):
    """The pre-commit hook in the clone's common git folder: found by every worktree of the clone.

    Not `--git-path hooks` (as in `default_pre_commit`): with a local `core.hooksPath` that resolves to that folder,
    but the offered mode must write into the common hooks folder (spec decision 2)."""
    return common_git_path(top, "hooks", "pre-commit")


# Per mode: the Claude Code settings file and the pre-commit hook path (from the top level).
MODES = {tasklib.COMMITTED: (CLAUDE_SHARED_FILE, lambda top: os.path.join(top, PRE_COMMIT_FILE)),
         tasklib.OFFERED: (CLAUDE_PERSONAL_FILE, common_pre_commit)}


def ensure_ignored(top, names, out):
    """Each of `names` is added to the clone's `info/exclude` (never committed, read by every worktree) unless git
    already ignores it by some pattern; a name that git tracks is reported, since ignoring does not stop tracking."""
    path = common_git_path(top, "info", "exclude")
    text = read(path)
    # --no-index: judge by the patterns alone, also for a file git tracks
    missing = [n for n in names if tasklib.git(top, "check-ignore", "-q", "--no-index", n).returncode != 0]
    if missing:
        sep = "" if not text or text.endswith("\n") else "\n"
        tasklib.write_atomic(path, text + sep + "".join(n + "\n" for n in missing))
    out(f"{os.path.relpath(path, top)}: {'added ' + ', '.join(missing) if missing else 'same'}")
    for n in names:
        if tasklib.git(top, "ls-files", "--error-unmatch", n).returncode == 0:
            out(f"{n}: tracked by git, so ignoring it has no effect; run 'git rm --cached {n}' to stop tracking it")


def hand_merge(rel):
    """The call a person adds to a pre-commit hook this command cannot write."""
    return f"""'python3 "{TOP}/{rel}/check_tasks.py" --pre-commit'"""


def install_mode(top):
    """`install_mode` of the repository's `tracker.toml` (committed when there is none)."""
    if not os.path.isfile(os.path.join(top, tasklib.CONFIG_FILE)):
        return tasklib.COMMITTED
    try:
        return tasklib.load_config(top).install_mode
    except tasklib.ConfigError as e:
        raise Failure(str(e)) from None


def install(repository, out=print):
    top = top_level(repository)
    mode = install_mode(top)
    offered = mode == tasklib.OFFERED
    claude_file, pre_commit_path = MODES[mode]
    rel = folder_in(top)
    anchor = top if offered else None  # the offered install writes the absolute path into its commands
    if anchor:
        refuse_unsafe(anchor, "repository path", "repository")
    # the session-start report
    check_cmd = run_if_present(f"{rel}/check_tasks.py", "--group-specs --warnings", "task lists not checked", anchor)
    check_marker = install_marker("check_tasks.py")

    def labelled_entries(tool):
        """(label, hook entry) pairs: each label travels with its entry."""
        return [("session-start check", ("SessionStart", MATCHERS["session"][tool], check_marker, check_cmd, COMMENT)),
                ("guard", ("PreToolUse", MATCHERS["guard"][tool], GUARD_MARKER, guard_command(rel, tool, anchor),
                           COMMENT))]

    # compute both settings files first: one that cannot be read stops the command before anything is written
    planned = []
    for tool, name in ((CLAUDE, claude_file), (CODEX, CODEX_CONFIG_FILE)):
        path, labelled = os.path.join(top, name), labelled_entries(tool)
        text, statuses = updated_text(tool, path, [entry for _, entry in labelled])
        planned.append((tool, path, name, text, [(label, status) for (label, _), status in zip(labelled, statuses)]))
    for tool, path, name, text, results in planned:
        write_if_changed(path, text, [status for _, status in results])
        for label, status in results:
            out(f"{name}: {label} {status}")
        if tool == CODEX:
            out(f"Codex: open /hooks in Codex and trust the hooks of {CODEX_CONFIG_FILE} if they are not trusted yet; "
                "Codex runs a new or changed hook only after that")

    hook_path = pre_commit_path(top)
    hook_name = os.path.relpath(hook_path, top)
    status = install_pre_commit(hook_path, f"{rel}/check_tasks.py", PRE_COMMIT_MARK, "tracker pre-commit")
    if status == "foreign":
        out(f"{hook_name}: exists and was not written by this command; left alone. Add the call "
            f"{hand_merge(rel)} to it by hand")
    else:
        out(f"{hook_name}: {status}")

    if offered:
        ensure_ignored(top, [claude_file, CODEX_CONFIG_FILE], out)
        # the effective value of any scope: a global or system one switches the common hook off as well
        effective = tasklib.git(top, "config", "--get", "core.hooksPath", text=True).stdout.strip()
        if effective:
            out(f"core.hooksPath is '{effective}' for this clone, so git does not run {hook_name}; add the call "
                f"{hand_merge(rel)} to the hook there by hand")
        return

    current = tasklib.git(top, "config", "--local", "core.hooksPath", text=True).stdout.strip()
    if current == HOOKS_DIR:
        out(f"core.hooksPath: {HOOKS_DIR} (same)")
    elif current:
        out(f"core.hooksPath is '{current}' in this clone; left alone. Run the pre-commit hook from there "
            f"or set it to {HOOKS_DIR} by hand")
    elif os.path.exists(default_hook := default_pre_commit(top)):
        out(f"core.hooksPath not set: it would switch off {default_hook}, which this clone runs now. Merge "
            f"{PRE_COMMIT_FILE} into it by hand, or merge that hook into {PRE_COMMIT_FILE} and run "
            f"'git config core.hooksPath {HOOKS_DIR}'")
    else:
        r = tasklib.git(top, "config", "--local", "core.hooksPath", HOOKS_DIR, text=True)
        if r.returncode != 0:
            raise Failure(f"could not set core.hooksPath ({r.stderr.strip()}); run "
                          f"'git config core.hooksPath {HOOKS_DIR}' by hand")
        out(f"core.hooksPath: {HOOKS_DIR}")


def main(argv):
    if len(argv) != 2:
        print("usage: install.py <repository>", file=sys.stderr)
        return 2
    try:
        install(argv[1])
    except Failure as e:
        print(f"install: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
