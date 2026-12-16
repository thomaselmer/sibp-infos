"""The guard's tracker-write check (a module of guard.py): shell commands and Claude Code's file tools.

A write to any file in a tracker folder (tasklib.tracker_folder_of: the checkout on branch `tracker` of a repository
with a `tracker.toml`; any repository, judged by the path) is refused, since agents change ticket state only through
`task.py` (W-113). Shell writes are found by shell_write (only when the command or its cwd names `-tracker`, as the
folder `<checkout>-tracker` does), plus `git reset --hard`, `git clean` and a discarding `git checkout|restore|stash`
run in the folder (they throw away Andreas's uncommitted hand edits); `git pull --ff-only` from the tracker branch of a
remote and a `git push` without force or deletion pass (W-125, W-129). A `git push` from any checkout of such a
repository is refused when it puts other work on the branch `tracker` of a remote, or overwrites or deletes it there:
every `task.py` pulls that branch, tooling included (check_push, W-129). Known gaps: a path put together from a folder
above the tracker folder (`os.path.join("..", "ws-tracker", "TASKS.md")`), and those of fast_forward_pull and
check_push.
Andreas's own edits never pass through the guard.
Codex's file-edit tool is not matched (its hook tool name is not known here): in Codex only shell writes are refused.
"""
import fnmatch
import itertools
import os
import re

from guard_repos import config_of, load_tasklib, Reason, wording
from guard_shell import (BRACES_RE, Folder, git_calls, git_dir_checkout, heredocs_in, resolve_dir, shell_made,
                         shell_segments, split_heredocs, strip_wrappers)

TASK_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "task.py")
IN_PLACE_FLAG_RE = re.compile(r"^(?:-\w*i|--in-place)")
# `open(<path>, "w")` (also `mode="w"`), the path may hold one level of calls (`os.path.join(a, b)`); `<path>.open("w")`
SCRIPT_WRITE_RE = re.compile(r"""open\((?:[^()]|\([^()]*\))*?,\s*(?:mode\s*=\s*)?['"](?:[wax]|r\+)|"""
                             r"""\.open\(\s*(?:mode\s*=\s*)?['"](?:[wax][bt+]*|r[bt]*\+[bt]*)['"]|"""
                             r"""\.write_(?:text|bytes)\(|writeFileSync\(""")
INTERPRETERS_RE = re.compile(r"^(?:python3?(?:\.\d+)?|node|ruby|perl)$")
STRING_LITERAL_RE = re.compile(r"""(['"])((?:(?!\1)[^\\\n]|\\.)*)\1""")
SCRIPT_OPTION_RE = re.compile(r"^(?:-\w*[ef]|--expression|--file)$")   # sed/perl/ruby: the next word is a script
PLACEHOLDER_RE = re.compile(r"\}|%s")   # the end of the last value put into a string (`f"{T}/x"`, `"%s/x" % T`)
VALUE_RE = re.compile(r"\{[^{}]*\}|%s")   # a value put into a string
FILE_PATTERN_RE = re.compile(r"\*.*\w$", re.DOTALL)   # `*.md`, `projects/*/TASKS.md`; not `**` or `*` alone
REPLACES_OR_REMOVES = {"cp", "mv", "truncate", "install", "rm", "touch"}
DISCARDING_GIT = {"checkout", "restore", "stash"}  # git subcommands that reset a named file's uncommitted lines
# git subcommands that leave a checkout's files, index and branches as they are (`fetch` without a refspec moves only
# remote refs): in the tracker folder every other one is refused, except the forms of READING_FORMS and SYNCING_GIT,
# so an agent never stages, commits or merges there and a decider's hand edits are never committed under an agent's
# change (W-121)
READING_GIT = {"status", "log", "show", "diff", "rev-parse", "ls-files", "ls-tree", "cat-file", "grep", "blame",
               "describe", "shortlog", "merge-base", "for-each-ref", "rev-list", "name-rev", "whatchanged",
               "ls-remote", "fetch", "help", "version", "check-ignore", "count-objects", "show-ref"}
# subcommands that only read in these forms: `git branch -a`, `worktree list`, `remote -v`, `config --get`, …
BRANCH_READING = {"-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--list", "-l", "--show-current",
                  "--contains", "--merged", "--no-merged", "--points-at", "--sort", "--format", "--no-color"}
READING_FORMS = {
    "branch": lambda a: lists_branches(a),
    "worktree": lambda a: a[:1] == ["list"],
    "remote": lambda a: not a or a[0] in ("-v", "--verbose", "show", "get-url"),
    "config": lambda a: bool({"--get", "--get-all", "--get-regexp", "--list", "-l"} & set(a)),
    "stash": lambda a: a[:1] in (["list"], ["show"]),
    "reflog": lambda a: not a or a[0] == "show" or a[0].startswith("-"),
}
# the only options `git pull` may carry beside `--ff-only`: any other may merge, rebase, stash or force
PULL_OPTION_RE = re.compile(r"^(?:-[qvnpt46]+|--(?:ff-only|quiet|verbose|progress|no-progress|stat|no-stat|prune|tags|"
                            r"no-tags|all|ipv4|ipv6|jobs=\d+|no-edit|no-rebase|no-autostash))$")
REMOTE_NAME_RE = re.compile(r"^\w[\w-]*$")                 # `origin`; a path (`.`, `../x`) or URL is none
PULLED_BRANCHES = ("tracker", "refs/heads/tracker")       # what a pull may name after the remote
TRACKER_REFS = (*PULLED_BRANCHES, "heads/tracker")        # the tracker branch in a push
SYNC_SETTINGS = ("remote.", "branch.", "url.", "include")  # `-c` settings that change what a pull or push exchanges
PUSH_OVERWRITES = ("--force", "--force-with-lease", "--force-if-includes", "--delete", "--mirror", "--prune")
PUSH_EVERY_BRANCH = ("--all", "--branches", "--mirror")
PUSH_OPTS_WITH_VALUE = ("--push-option", "--receive-pack", "--exec", "--repo")
SYNC_RE = re.compile(r"\bgit\b.*\b(?:pull|push)\b", re.DOTALL)
SYNC_HINT = (". Of `git pull` and `git push`, only `git pull --ff-only` from the remote's tracker branch (no merge or "
             "rebase) and a push without force or deletion pass there")
TRACKER_WAY_FORWARD = ("Rule: agents change ticket state only through task.py, which locks the tracker folder and "
                       "commits each change at once; {who} edits it by hand. Way forward: make the change with "
                       "`{task}` (`{task} --help` lists its commands), or ask {who} (W-113).")
PUSH_WAY_FORWARD = ("`git push` with `{word}` puts other work on the remote's branch `tracker`, or overwrites or "
                    "deletes it; the next task.py of any session pulls it into the tracker folder, tooling included. "
                    "Rule: only task.py and {who} bring commits there; the branch `tracker` itself may be pushed, "
                    "without force or deletion. Way forward: leave the work on its own branch and ask {who} to land "
                    "it; change ticket state with `{task}` (W-129).")


def split_options(args):
    """(options, other words) of the words after a git subcommand."""
    return [w for w in args if w.startswith("-")], [w for w in args if not w.startswith("-")]


def lists_branches(args):
    """Whether `git branch <args>` only lists: listing options only, and names only as patterns of a listing
    (`--list`, `-l`) or as the commit of a filter (`--contains <commit>`, …)."""
    options, names = split_options(args)
    if any(w.split("=")[0] not in BRANCH_READING for w in options):
        return False
    return not names or bool({"--list", "-l", "--contains", "--merged", "--no-merged", "--points-at"} & set(options))


def fast_forward_pull(args):
    """Whether `git pull <args>` can only move the checked-out branch forward: `--ff-only`, no option outside
    PULL_OPTION_RE, no word the shell changes (shell_made), and from nowhere but the tracker branch of a remote: no
    words, a remote's name, or that and PULLED_BRANCHES. Any other source (`. topic`, a path, a URL, `origin topic`)
    would merge unreviewed work, also tooling the guard runs at once (W-129). Without a branch the configured upstream
    decides. Not seen: an upstream or remote changed in the git config before, work pushed to the remote's tracker
    branch before."""
    options, words = split_options(args)
    from_tracker = not words or (REMOTE_NAME_RE.match(words[0]) is not None
                                 and (len(words) == 1 or (len(words) == 2 and words[1] in PULLED_BRANCHES)))
    return ("--ff-only" in options and all(map(PULL_OPTION_RE.match, options)) and not any(map(shell_made, args))
            and from_tracker)


def is_option(word, options):
    """Whether `word` is one of the long `options`; git also takes their beginnings (`--forc`)."""
    return len(word) > 2 and word.startswith("--") and any(o.startswith(word.split("=")[0]) for o in options)


def overwrites(word):
    """Whether the `git push` option `word` overwrites or deletes: PUSH_OVERWRITES, `-f` or `-d` (also in `-uf`)."""
    if word.startswith("--"):
        return is_option(word, PUSH_OVERWRITES)
    return word.startswith("-") and bool({"f", "d"} & set(word[1:].split("o")[0]))  # after `-o` comes its value


def plain_push(args):
    """Whether `git push <args>` overwrites and deletes nothing: no option that does (overwrites), no `+<ref>` or
    `:<ref>`, no word the shell changes (shell_made). Not seen: a `remote.*` setting in a git config
    file that forces or mirrors."""
    return not any(overwrites(w) if w.startswith("-") else
                   w.startswith("+") or (w.startswith(":") and w != ":") or shell_made(w) for w in args)


def misused_tracker_push(args, own):
    """The word by which `git push <args>` puts other work than the local branch `tracker` on a remote's branch
    `tracker`, or overwrites or deletes that, or None. `own`: the names of the local tracker branch where the push
    runs. Every destination is taken for the tracker's remote, whatever remote is named. A word the shell changes is
    refused only when it names `tracker`. A dry run and a tag (`tag <name>`) pass."""
    options, words, rest = [], [], iter(args)
    for w in rest:
        if w.startswith("-"):
            options.append(w)
            if w in PUSH_OPTS_WITH_VALUE or re.match(r"^-[a-zA-Z46]*o$", w):
                next(rest, None)
        else:
            words.append(w)
    if any(w.startswith("--dry") and is_option(w, ("--dry-run",)) or re.match(r"^-[a-zA-Z46]*n", w.split("o")[0])
           for w in options):
        return None
    forced = next(filter(overwrites, options), None)
    if forced and any(is_option(w, PUSH_EVERY_BRANCH) for w in options):
        return forced
    for at, w in enumerate(words[1:], 1):
        if at > 1 and words[at - 1] == "tag":
            continue
        source, colon, target = w.removeprefix("+").partition(":")
        target = target if colon else source
        overwriting = forced or w.startswith("+")
        if BRACES_RE.search(w):
            if "tracker" in w:
                return w
        elif colon and not source and not target:      # `:` pushes every branch both sides have
            if overwriting:
                return w
        elif any(fnmatch.fnmatchcase(ref, target) for ref in TRACKER_REFS):
            if overwriting or (source not in own and source != target):
                return w
    return None


SYNCING_GIT = {"pull": fast_forward_pull, "push": plain_push}  # exchange commits without touching anyone's work (W-125)


def harmless(sub, sub_args):
    """Whether `git <sub> <sub_args>` is allowed in a tracker folder: it leaves the checkout as it is (READING_GIT,
    READING_FORMS) or only exchanges commits with the remote (SYNCING_GIT)."""
    forms = READING_FORMS.get(sub) or SYNCING_GIT.get(sub)
    return sub in READING_GIT or (forms is not None and forms(sub_args))


def in_tracker_folder(cwd, word):
    """True when `word`, taken from `cwd`, is a tracker folder or lies in one (tasklib.tracker_folder_of); a path that
    cannot be known (`$X`, no cwd) is not."""
    if word.startswith("-"):   # an option (`rm -f`, `tee -a`), never a path
        return False
    path = resolve_dir(cwd, word)
    return path is not None and load_tasklib().tracker_folder_of(path) is not None


def file_exists(path):
    """Whether `path` is a file or a `*` pattern (FILE_PATTERN_RE) matching one."""
    if os.path.isfile(path):
        return True
    if not FILE_PATTERN_RE.search(path):
        return False
    import glob  # noqa: PLC0415 — only for a pattern
    return any(map(os.path.isfile, glob.iglob(path)))


def script_writes(script, args, cwd, is_target):
    """The target file an interpreter script writes, or None: the script opens a file for writing and its text names an
    existing target file, as an argument of the interpreter or as a string literal whose whole text is the path (taken
    from `cwd`). A path put together from a target folder (the cwd, an argument or a literal), folders below it
    (`T / "projects" / "p"`) and a file name in it
    (`T + "/TASKS.md"`, `os.path.join(T, "TASKS.md")`, `f"{T}/TASKS.md"`, `"%s/TASKS.md" % T`) names that file too,
    and so does a pattern that matches one (`projects/*/TASKS.md`, also `TASKS{,_Done}.md` as an argument), a value put
    in before the file name counting as `*` (`f"{T}/projects/{p}/TASKS.md"`). A folder
    alone (also one the script walks through), a short word such as the open mode, a file that does not exist yet
    (W-120, W-125) and a mention inside longer text (W-98) are data."""
    if not SCRIPT_WRITE_RE.search(script):
        return None

    def target(path, exists):
        resolved = resolve_dir(cwd, path)
        return (resolved is not None and ("*" not in path or is_target(cwd, path))     # no search outside a target
                and exists(resolved) and is_target(cwd, path))
    given = (BRACES_RE.sub("*", w) for w in args)
    words = list(dict.fromkeys([*given, *(m.group(2) for m in STRING_LITERAL_RE.finditer(script))]))
    patterns = [p for p in (VALUE_RE.sub("*", w) for w in words if VALUE_RE.search(w))
                if "/" in p and "*" not in os.path.basename(p)]
    folders = [w for w in (".", *words) if target(w, os.path.isdir)]
    tails = [PLACEHOLDER_RE.split(w)[-1].lstrip("/") for w in words]
    tails += [p.partition("/")[2] for p in patterns if p.startswith("*")]
    tails = list(dict.fromkeys(filter(None, tails))) if folders else []
    seen = {os.path.realpath(resolve_dir(cwd, folder)) for folder in folders}
    for folder in folders:  # grows while folders below a found one are named, each real folder once
        for below in (os.path.join(folder, tail) for tail in tails):
            if target(below, os.path.isdir) and (real := os.path.realpath(resolve_dir(cwd, below))) not in seen:
                seen.add(real)
                folders.append(below)
    joined = (os.path.join(folder, tail) for folder in folders for tail in tails)
    whole = (p for p in patterns if not p.startswith("*"))
    return next((path for path in itertools.chain(words, whole, joined) if target(path, file_exists)), None)


def without_script(args):
    """The words of a `sed`/`perl`/`ruby` call without its script: the word after `-e`/`-f` (also `-pie`), else the
    first word that is no option. A script such as `s/a/b/` is no path (review of W-113)."""
    out, skip, given = [], False, any(SCRIPT_OPTION_RE.match(w) for w in args)
    for w in args:
        if skip:
            skip = False
        elif SCRIPT_OPTION_RE.match(w):
            out.append(w)
            skip = True
        elif not given and not w.startswith("-"):
            given = True
        else:
            out.append(w)
    return out


def git_writes(args, cwd, is_target):
    """The target a `git <args>` call writes, or None: `checkout`/`restore`/`stash` of a target path (its
    uncommitted lines; `git restore --staged` only unstages), or, in a directory that is a target, every call that
    is not harmless (the directory is returned). `-C <dir>`, `--work-tree` and `--git-dir` (its
    checkout: the folder holding `.git`) move the directory."""
    directory, rest, sets_sync = cwd, list(args), False

    def moved(value):
        return resolve_dir(directory, value) if directory or os.path.isabs(value) else None
    while rest and rest[0].startswith("-"):
        option, _, inline = rest.pop(0).partition("=")
        if option in ("-C", "-c", "--work-tree", "--git-dir") and not inline and rest:
            inline = rest.pop(0)
        sets_sync |= option in ("-c", "--config-env") and inline.lower().startswith(SYNC_SETTINGS)
        if option in ("-C", "--work-tree"):
            directory = moved(inline)
        elif option == "--git-dir":
            directory = moved(git_dir_checkout(inline))
    if not rest:
        return None
    sub, sub_args = rest[0], rest[1:]
    unstage_only = sub == "restore" and "--staged" in sub_args and not {"--worktree", "-W"} & set(sub_args)
    discards = sub in DISCARDING_GIT and not unstage_only and not harmless(sub, sub_args)
    if discards:
        hit = next((w for w in sub_args if is_target(directory, w)), None)
        if hit:
            return hit
    allowed = harmless(sub, sub_args) and not (sets_sync and sub in SYNCING_GIT)
    return directory if directory and not allowed and is_target(directory, ".") else None


def shell_write(command, is_target, cwd=None):
    """The word a shell command writes for which `is_target(cwd, word)` holds, or None: a redirect or `tee` onto it,
    an in-place `sed`/`perl`/`ruby`, `cp`/`install`/`dd`/`ln` onto it, `mv` of it, `truncate`/`rm`/`touch`, `patch`
    in it, `git checkout`/`restore`/`stash` of it or any git call run in it that is not harmless (git_writes,
    `-C <dir>` respected), or an interpreter's inline script (`-c`, heredoc)
    that names it (`script_writes`) and opens a file for writing. A heredoc fed to another program is data; a
    `sed`/`perl`/`ruby` script is no path (without_script). Paths are taken from `cwd` as moved by `cd` (Folder).
    Known gaps:
    commands inside `bash -c`/`eval` (only their redirects are seen), a `$(…)` inside double quotes, a script file
    run with the path as argument, `GIT_DIR`/`GIT_WORK_TREE` set in the environment, and programs not listed
    (`awk -i inplace`, editors)."""
    shell, bodies = split_heredocs(command)
    folder = Folder(cwd)
    for words, redirects in shell_segments(shell, keep_redirects=True, groups=True):
        own_bodies, cwd = heredocs_in(words, redirects, bodies), folder.cwd
        for op, target in redirects:
            duplicates = op.endswith("&") and (target.isdigit() or target == "-")   # `2>&1`, `>&-`: no file
            if ">" in op and not duplicates and is_target(cwd, target):
                return target
        words = strip_wrappers(words)
        if not words or folder.takes(words):
            continue
        program, args = os.path.basename(words[0]), words[1:]
        # the interpreter, also behind a launcher (`uv run python3 …`); perl/ruby -i are in-place edits (below)
        at = next((i for i, w in enumerate(words) if INTERPRETERS_RE.match(os.path.basename(w))), None)
        in_place = os.path.basename(words[at]) in ("perl", "ruby") if at is not None else False
        if at is not None and not (in_place and any(IN_PLACE_FLAG_RE.match(w) for w in words[at + 1:])):
            script_args = words[at + 1:]
            name = script_writes("\n".join(script_args + own_bodies), script_args, cwd, is_target)
            if name:
                return name
        if program == "git":
            written = git_writes(args, cwd, is_target)
            if written:
                return written
            continue
        if program in ("sed", "perl", "ruby"):
            args = without_script(args)
        if program == "patch" and cwd and is_target(cwd, "."):  # the files it writes are named in the patch
            return cwd
        hits = [w for w in args if is_target(cwd, w.split("=")[-1])]
        if not hits:
            continue
        if program == "patch":  # `-d <dir>`, `-o <file>` or the file to patch
            return hits[-1]
        name = hits[-1]
        if program in ("cp", "install") and not is_target(cwd, args[-1]):
            continue
        if program in REPLACES_OR_REMOVES or program == "tee":
            return name
        if program == "ln" and is_target(cwd, args[-1]):
            return args[-1]
        if program == "dd" and any(w.startswith("of=") for w in hits):
            return name
        if program in ("sed", "perl", "ruby") and any(IN_PLACE_FLAG_RE.match(w) for w in args):
            return name
    return None


def tracker_refusal(event, what):
    """[Reason] refusing `what` (a write into a tracker folder) with the way forward."""
    tasklib, root = load_tasklib(), config_of(event.root).root
    way = TRACKER_WAY_FORWARD.format(who=wording(event.root).who, task=tasklib.shown_path(TASK_SCRIPT, root))
    return [Reason(event.root, f"{what}. {way}")]


def check_shell_write(event, command):
    """[Reason] of the shell command `command` when it writes into a tracker folder (any repository).
    guard.check_shell asks only for a command that names `-tracker` (or runs in such a folder) and matches its
    WRITE_HINT, which must know every write form of shell_write."""
    word = shell_write(command, in_tracker_folder, event.cwd)
    if word is None:
        return []
    hint = SYNC_HINT if SYNC_RE.search(command) else ""
    return tracker_refusal(event, f"A shell command writes {word.split('=')[-1]} in a tracker folder{hint}")


def check_tracker_edit(event, path):
    """[Reason] of a file tool writing the file `path` in a tracker folder (tasklib.tracker_folder_of; any
    repository, judged by the path). A relative path is taken from the cwd."""
    path = os.path.normpath(os.path.join(event.cwd, os.path.expanduser(path)))
    folder = load_tasklib().tracker_folder_of(path)
    if folder is None:
        return []
    shown = load_tasklib().shown_path(folder, config_of(event.root).root)
    return tracker_refusal(event, f"The {event.tool} tool writes {os.path.relpath(path, folder)} in the tracker "
                                  f"folder {shown}")


def check_push(event, command):
    """[Reason] of a `git push` in `command` that misuses the branch `tracker` (misused_tracker_push), from any checkout
    of a repository with a tracker folder; a directory that cannot be known is taken for the cwd. Not seen: a refspec or
    remote set in the git config or with `-c`, a push inside a script file, and plumbing (`git send-pack`,
    `git update-ref`)."""
    for directory, sub, args in git_calls(command, event.cwd):
        if sub != "push":
            continue
        directory, tasklib = directory or event.cwd, load_tasklib()
        if not directory or tasklib.repository_tracker(directory) is None:
            continue
        own = (*TRACKER_REFS, "HEAD", "@") if tasklib.tracker_folder_of(directory) else TRACKER_REFS
        word = misused_tracker_push(args, own)
        if word:
            task = tasklib.shown_path(TASK_SCRIPT, config_of(event.root).root)
            return [Reason(event.root, PUSH_WAY_FORWARD.format(word=word, who=wording(event.root).who, task=task))]
    return []
