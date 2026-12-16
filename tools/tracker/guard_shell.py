"""Reading shell commands for the guard (a module of guard.py): words, redirects, heredocs, groups, `cd`.

Pure text reading; nothing is run. What cannot be known without running the shell (a variable, `cd -`) is reported as
unknown, and each check decides what that means. Used by guard_merges and guard_tracker, and by the workspace's
container-volume check (`scripts/container_volumes.py` on the working branch), which needs no other module of the guard.
"""
import os
import re

VAR_RE = re.compile(r"^\w+=")
WRAPPERS = {"env", "time", "command", "builtin", "exec", "nohup", "nice", "timeout", "xargs", "!", "{", "}",
            "if", "then", "elif", "else", "while", "until", "do"}   # shell keywords before a command
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
HEREDOC_RE = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)\\?(\w+)\1")
HEREDOC_MARK = "\1heredoc"
HEREDOC_MARK_RE = re.compile(rf"{HEREDOC_MARK}(\d+)")
GROUP_OPEN, GROUP_CLOSE = ["("], [")"]   # the words of the marks around a `( … )` group
BRACES_RE = re.compile(r"\{[^{}]*(?:,|\.\.)[^{}]*\}")   # a brace expansion: `{a,b}`, `{1..3}`


def split_commands(command):
    """A shell command as a list of simple commands, each a list of unquoted words (rules: `shell_segments`)."""
    return [words for words, _ in shell_segments(command)]


def closing_paren(command, at):
    """The index of the `)` matching the `(` at `at` (quotes skipped), or len(command) when it is missing."""
    depth, quote = 0, None
    for j in range(at, len(command)):
        c = command[j]
        if quote:
            quote = None if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return j
    return len(command)


def shell_segments(command, keep_redirects=False, groups=False):
    """The simple commands of a shell command as (unquoted words, redirects). Splits on ; & | newline and parentheses
    outside quotes and drops `# …` comments; an unbalanced quote runs to the end (the merge is still seen; Bash
    refuses such a command, so it writes nothing). Without `keep_redirects` redirects stay plain word characters and
    the list is empty. With it,
    each unquoted `>`, `>>`, `>|`, `>&`, `&>`, `&>>` or `<` (with a leading fd number) and its target word go into
    redirects as (operator, target), wherever they stand in a word; a `$(…)`, `<(…)` or `>(…)` stays in its word as
    `$()`, `<()`, `>()` and its body is split into simple commands of its own. With `groups`
    the marks GROUP_OPEN and GROUP_CLOSE stand around the commands of each group and substitution (see Folder)."""
    segments, words, redirects, word, quote, i, pending = [], [], [], None, None, 0, None
    n = len(command)
    braces = 0      # the open `${`: a `#` in one starts no comment (`${x/ #/-}`)
    parens = [0]    # the open `(`, one count per `case` around them: a `)` beyond its count ends a pattern, no group

    def end_word():
        nonlocal word, pending
        if word is not None:
            if word in ("case", "esac") and all(w in WRAPPERS for w in words):
                if word == "case":
                    parens.append(0)
                elif len(parens) > 1:
                    parens.pop()
            if pending:
                redirects.append((pending, word))
                pending = None
            else:
                words.append(word)
            word = None

    def end_segment():
        nonlocal words, redirects, pending
        end_word()
        if words or redirects:
            segments.append((words, redirects))
        words, redirects, pending = [], [], None

    while i < n:
        c = command[i]
        i += 1
        if quote:
            if c == quote:
                quote = None
            elif c == "\\" and quote == '"' and i < len(command):
                word += command[i]
                i += 1
            else:
                word += c
        elif c in "'\"":
            quote, word = c, word or ""
        elif c == "\\" and i < len(command):
            if command[i] != "\n":
                word = (word or "") + command[i]
            i += 1
        elif c in " \t":
            end_word()
        elif keep_redirects and c in "$<>" and command[i:i + 1] == "(":
            close = closing_paren(command, i)
            inner = shell_segments(command[i + 1:close], keep_redirects, groups)
            segments.extend([(GROUP_OPEN, []), *inner, (GROUP_CLOSE, [])] if groups else inner)
            word = (word or "") + c + "()"
            i = close + 1
        elif keep_redirects and (c in "<>" or (c == "&" and command[i:i + 1] == ">")):
            fd = word if word is not None and word.isdigit() else ""
            if fd:
                word = None
            else:
                end_word()
            op = c
            if c == "&":
                op, i = op + ">", i + 1
            if c == "<":
                while command[i:i + 1] == "<":
                    op, i = op + "<", i + 1
            elif command[i:i + 1] == ">" or (op == ">" and command[i:i + 1] in ("|", "&")):
                op, i = op + command[i], i + 1
            pending = fd + op
        elif c == "#" and word is None and not braces:
            i = command.find("\n", i) if "\n" in command[i:] else n
        elif c in ";&|\n()":
            end_segment()
            if c == "(" or (c == ")" and (parens[-1] or len(parens) == 1)):
                parens[-1] = max(0, parens[-1] + (1 if c == "(" else -1))
                if groups:
                    segments.append((GROUP_OPEN if c == "(" else GROUP_CLOSE, []))
        else:
            if c == "{" and (word or "").endswith("$"):
                braces += 1
            elif c == "}" and braces:
                braces -= 1
            word = (word or "") + c
    end_segment()
    return segments


def strip_wrappers(words):
    """`words` without leading VAR=value words and wrapper commands (env, time, xargs, …) with their options."""
    words = list(words)
    while words:
        if VAR_RE.match(words[0]):
            words.pop(0)
        elif os.path.basename(words[0]) in WRAPPERS:
            name = os.path.basename(words.pop(0))
            while words and (words[0].startswith("-") or VAR_RE.match(words[0])
                             or (name in ("nice", "timeout") and re.match(r"^\d+[smhd]?$", words[0]))):
                words.pop(0)
        else:
            break
    return words


def unresolvable(word):
    """True when `word` (a directory, branch or revision) cannot be known without running the shell: `-` (the previous
    one) or a word with a variable or command substitution."""
    return word == "-" or re.search(r"[$`]", word) is not None


def shell_made(word):
    """True when the shell makes other words of `word`: a variable, a command substitution or a brace expansion."""
    return unresolvable(word) or BRACES_RE.search(word) is not None


def resolve_dir(cwd, target):
    """`target` taken from `cwd`; None when it cannot be known without running the shell."""
    if unresolvable(target):
        return None
    target = os.path.expanduser(target)
    if target.startswith("~"):
        return None
    if os.path.isabs(target):
        return os.path.normpath(target)
    return os.path.normpath(os.path.join(cwd, target)) if cwd else None


class Quotes:
    """Whether a place in a command, read line by line without heredoc bodies, is live shell: in no quotes (a `$(…)`
    inside double quotes is live again) and behind no `#` of the line."""

    def __init__(self):
        self._open, self.live = [], True        # the open `'`, `"` and `(`, the innermost last

    def read(self, text, comment=False):
        """Go over `text`, the next part of a line; `comment`: an earlier part of it began a comment. Returns whether
        one is open now."""
        at = 0
        while at < len(text) and not comment:
            c, top = text[at], self._open[-1] if self._open else None
            at += 1
            if top == "'":
                if c == "'":
                    self._open.pop()
            elif c == "\\":
                at += 1
            elif top == '"':
                if c == '"':
                    self._open.pop()
                elif c == "$" and text[at:at + 1] == "(":
                    self._open.append("(")
                    at += 1
            elif c in "'\"(":
                self._open.append(c)
            elif c == ")" and top:
                self._open.pop()
            elif c == "#" and (at == 1 or text[at - 2] in " \t;&|("):
                comment = True
        self.live = not comment and (not self._open or self._open[-1] == "(")
        return comment


def split_heredocs(command):
    """(the command with heredoc bodies taken out, [each body's text] in order): a body is data, not shell. The tag of
    the n-th body becomes HEREDOC_MARK n in the command, so a body is found from the word or redirect that holds the
    mark (heredocs_in), also inside quotes (`"$(cat <<EOF`). A `<<` without a closing line, in quotes or in a comment
    (Quotes) is none, so nothing after it is hidden."""
    shell, bodies, lines, at, quotes = [], [], command.split("\n"), 0, Quotes()
    while at < len(lines):
        line, at = lines[at], at + 1
        kept, done, comment = "", 0, False
        for m in HEREDOC_RE.finditer(line):
            comment = quotes.read(line[done:m.start()], comment)
            kept, done = kept + line[done:m.start()], m.start()
            end = next((i for i in range(at, len(lines)) if lines[i].strip() == m.group(2)), None)
            if end is not None and quotes.live:
                kept, done = f"{kept}<<{HEREDOC_MARK}{len(bodies)} ", m.end()
                bodies.append("\n".join(lines[at:end]))
                at = end + 1
        quotes.read(line[done:], comment)
        shell.append(kept + line[done:])
    return "\n".join(shell), bodies


def heredocs_in(words, redirects, bodies):
    """The `bodies` (split_heredocs) whose marks stand in a command's words or redirect targets."""
    found = HEREDOC_MARK_RE.findall("\n".join([*words, *(target for _, target in redirects)]))
    return [bodies[int(n)] for n in found if int(n) < len(bodies)]


def cd_target(cwd, args):
    """The folder after `cd <args>`: options skipped (review S2); None for one `resolve_dir` cannot know."""
    rest = [a for a in args if not a.startswith("-") or a == "-"]
    return resolve_dir(cwd, rest[0] if rest else "~")


class Folder:
    """The folder a walk over `shell_segments(…, groups=True)` is in: `cwd`, moved by `cd` and put back at the end of a
    `( … )` group or substitution."""

    def __init__(self, cwd):
        self.cwd, self._outer = cwd, []

    def takes(self, words):
        """Follow a group mark or `cd`; whether `words` was one."""
        if words == GROUP_OPEN:
            self._outer.append(self.cwd)
        elif words == GROUP_CLOSE:
            if self._outer:
                self.cwd = self._outer.pop()
        elif words and os.path.basename(words[0]) == "cd":
            self.cwd = cd_target(self.cwd, words[1:])
        else:
            return False
        return True


def git_subcommand(words, cwd):
    """(directory, subcommand, arguments) of a `git …` word list, or None without a subcommand. Global options are
    skipped; `-C <dir>` and `--git-dir <dir>/.git` move the directory (None when it cannot be resolved)."""
    here, i = cwd, 1
    while i < len(words) and words[i].startswith("-"):
        option, inline, value = words[i].partition("=")
        if option in GIT_OPTS_WITH_VALUE and not inline:
            i += 1
            value = words[i] if i < len(words) else ""
        if option == "-C":
            here = resolve_dir(here, value)
        elif option == "--git-dir":
            here = resolve_dir(here, git_dir_checkout(value))
        i += 1
    return (here, words[i], words[i + 1:]) if i < len(words) else None


def git_dir_checkout(value):
    """The checkout of a `--git-dir` value: the folder that holds `.git`, else the value itself."""
    value = value.rstrip("/")
    return (os.path.dirname(value) or ".") if os.path.basename(value) == ".git" else value


def runs_input(words):
    """Whether a command starts a shell that runs what it is fed: `bash`, `sudo bash -s`, `docker exec -i c sh`,
    `bash <(…)`, `bash -c "$(cat <<E …)"`; not one with a script file (`bash x.sh`)."""
    at = next((k for k, w in enumerate(words) if os.path.basename(w) in SHELLS), None)
    rest = words[at + 1:] if at is not None else []
    rest = [w for before, w in zip(["", *rest], rest) if not re.match(r"^[-+]\w*[oO]$", before)]   # `-euo pipefail`
    return at is not None and ("-s" in rest or any(HEREDOC_MARK in w for w in rest)
                               or all(w[:1] in ("-", "+") or w in ("<()", "/dev/stdin") for w in rest))


def feeds_shell(words, redirects, with_shell):
    """Whether a heredoc of this command is run by a shell: the command is one that does (runs_input, `eval`,
    `source`), or it prints it (`cat`, `tee`), not into a file only, while the whole command has one (`with_shell`:
    `cat <<E | bash`)."""
    prog = os.path.basename(words[0])
    into_file = any(op in (">", ">>", ">|", "1>", "1>>", "&>", "&>>") for op, _ in redirects)
    return prog in ("eval", "source", ".") or runs_input(words) or (
        with_shell and prog in ("cat", "tee") and not into_file)


def git_calls(command, cwd):
    """[(directory, subcommand, arguments)] of every git call in a shell command, in order (git_subcommand); `cd`
    moves the directory (Folder). Quotes are honoured; a call inside a `bash -c`/`sh -c`/`eval` string or a heredoc
    that a shell runs (feeds_shell) is found, one inside `$( )` in double quotes or sent through `ssh` is not. Any
    other heredoc body is data."""
    calls, folder = [], Folder(cwd)

    def walk(command, depth):
        shell, bodies = split_heredocs(command)
        segments = [(strip_wrappers(words), redirects)
                    for words, redirects in shell_segments(shell, keep_redirects=True, groups=True)]
        with_shell = bool(bodies) and any(runs_input(words) for words, _ in segments)
        for words, redirects in segments:
            if not words or folder.takes(words):
                continue
            prog = os.path.basename(words[0])
            if prog == "git":
                parsed = git_subcommand(words, folder.cwd)
                if parsed:
                    calls.append(parsed)
                continue
            scripts = heredocs_in(words, redirects, bodies) if feeds_shell(words, redirects, with_shell) else []
            if prog == "eval":
                scripts.insert(0, " ".join(words[1:]))
            elif prog in SHELLS:
                at = next((k for k, w in enumerate(words[1:-1], 1) if re.match(r"^-[a-z]*c[a-z]*$", w)), None)
                scripts[:0] = [] if at is None else [words[at + 1]]
            for script in scripts if depth < 3 else ():
                before = folder.cwd
                walk(script, depth + 1)
                if prog not in ("eval", "source", "."):     # a shell of its own: its `cd` ends with it
                    folder.cwd = before

    walk(command, 0)
    return calls
