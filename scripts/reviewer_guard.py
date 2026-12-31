"""Refuse each call of a reviewer here that is not a review's to make.

R344 in `project-standards`, design decision 32 of `add-pr-cost-calculator` and DR-368 give what
it does. A reviewer is a subagent that a session starts by the type `reviewer`, which
`.claude/agents/reviewer.md` defines. The hook that `.claude/settings.json` registers before
every tool call hands a call to this program where the call's input names that type, and Claude
Code then refuses the call where this program exits with 2. It passes Read, Grep and Glob,
SubagentHandback, by which a reviewer hands in its report, the skills of three of the reviews and
of the reviewer's brief, and a Bash command that is plain: one that runs a program of a short list,
with words, quotes, pipes, the shell's and, or and semicolon and redirections to files, and of
git and `gh` only what reads or works locally. It refuses what it cannot read.

It reads the command that it is given, so one that a script, git's configuration or a program
such as `python3 -c` runs for the reviewer passes it (T393's residual, DR-372).

Usage: python3 -I scripts/reviewer_guard.py < CALL

CALL is what Claude Code gives a `PreToolUse` hook on its standard input. Exit 0 where the call
passes, or is not a reviewer's, and 2, saying why on the error stream, where it does not.
"""

from __future__ import annotations

import json
import os
import posixpath
import sys
from collections.abc import Callable
from functools import partial
from typing import Any, NoReturn

# What a `PreToolUse` hook exits with to have Claude Code refuse the call.
REFUSED = 2
# The type of the agent whose calls it judges, as a hook's input names it.
REVIEWER = "reviewer"
# The tools that a reviewer uses with any input, beside Skill and Bash: its reads, and the one by
# which Claude Code has a subagent give its report to the session that started it (A73).
TOOLS = frozenset({"Read", "Grep", "Glob", "SubagentHandback"})
# The skills that a reviewer loads: three of the reviews and its brief. It runs the change itself in
# place of the fourth, `/verify`, which only a person can start (DR-373).
SKILLS = frozenset({"simplify", "security-review", "code-review", "review-brief"})

# The programs that a reviewer runs, by name.
PROGRAMS = frozenset(
    ["grep", "rg", "ls", "cat", "head", "tail", "wc", "sort", "uniq", "diff", "cmp", "comm"]
    + ["nl", "cut", "tr", "column", "tac", "rev", "fold", "od", "xxd", "jq", "find", "stat"]
    + ["file", "realpath", "dirname", "basename", "tree", "du", "df", "cd", "pwd", "echo"]
    + ["true", "false", "date", "sleep", "which", "uname", "whoami", "id", "sha256sum"]
    + ["sha1sum", "md5sum", "mkdir", "touch", "rm", "tee", "shellcheck", "python", "python3"]
    + ["pytest", "ruff", "mypy", "mutmut", "sh", "bash", "git", "gh"]
)
# Those of them that a reviewer may run by a path too, as from a virtual environment.
BY_PATH = frozenset({"python", "python3", "pytest", "ruff", "mypy", "mutmut"})
# The only modules that Python runs here by -m.
MODULES = frozenset({"pytest", "mypy", "mutmut", "ruff"})
# The programs of Python that install from elsewhere, refused by a path.
INSTALLERS = frozenset({"pip", "pip3", "uv", "ensurepip"})
# The folders whose scripts Python runs here, and those of installed packages.
SCRIPTS = frozenset({"scripts", "tests"})
PACKAGES = frozenset({"site-packages", "dist-packages"})
# The one script that a shell runs here.
VERIFY = "/scripts/verify-openspec.sh"
# Where a file is a device, such as standard input.
DEVICES = ("/dev/", "/proc/", "//dev/", "//proc/")
# The parts of a path by which bash opens a connection in a redirection.
CONNECTIONS = ("/dev/tcp/", "/dev/udp/")
FIND_RUNS = frozenset({"-exec", "-execdir", "-ok", "-okdir"})
RG_RUNS = frozenset({"--pre", "--hostname-bin"})
# Python's options that end what it reads, and the letters that take a value.
PYTHON_TELLS = frozenset({"--version", "--help", "-V", "-h"})
PYTHON_VALUES = "WX"
# pytest's options that send what it finds, loosen what it runs or read from a terminal, and
# the short letters that loosen it, and those that take the rest of their word as a value.
PYTEST_LOOSENS = frozenset(
    ["--pastebin", "--override-ini", "--config-file", "--trace", "--pdb", "--pdbcls"]
)
PYTEST_LETTERS = "oc"
PYTEST_VALUES = "kmpr"

GIT_READS = frozenset(
    ["log", "diff", "show", "status", "rev-parse", "ls-files", "ls-tree", "grep", "blame"]
    + ["fetch", "cat-file", "merge-base", "diff-tree", "rev-list", "describe", "shortlog"]
    + ["clone", "checkout", "switch", "stash", "branch", "worktree", "restore", "name-rev"]
    + ["for-each-ref", "show-ref", "range-diff", "version", "help", "init", "remote", "reflog"]
    + ["ls-remote", "cherry", "show-branch", "check-attr", "count-objects"]
)
GIT_GLOBAL = frozenset(
    ["--no-pager", "-P", "--no-optional-locks", "--bare", "--literal-pathspecs", "--version"]
    + ["--help"]
)
# git's own options that name a folder in the next word, or after an equals sign.
GIT_FOLDERS = frozenset({"-C", "--git-dir", "--work-tree"})
GIT_FOLDER_IS = ("--git-dir=", "--work-tree=")
GIT_TELLS = frozenset({"--version", "--help"})
# Options of a git command: the long ones, which git also takes cut short, and short letters.
Options = tuple[tuple[str, ...], str]
NO_OPTIONS: Options = ((), "")
# Those with which git runs a command of its own.
GIT_RUNS: dict[str, Options] = {
    "fetch": (
        ("--upload-pack", "--receive-pack", "--config", "--exec", "--template")
        + ("--recurse-submodules",),
        "",
    ),
    "clone": (
        ("--upload-pack", "--receive-pack", "--config", "--exec", "--template")
        + ("--recurse-submodules", "--recursive"),
        "uc",
    ),
    "remote": (("--upload-pack", "--receive-pack", "--exec"), "u"),
    "ls-remote": (("--upload-pack", "--exec"), "u"),
    "grep": (("--open-files-in-pager",), "O"),
    "init": (("--template",), ""),
}
# The short letters of a git command that take the rest of their word as a value.
GIT_VALUES = {"grep": "efABCm"}
# Those that take the next word as their value, given apart.
GIT_TAKES: dict[str, Options] = {
    "clone": (
        ("--depth", "--branch", "--origin", "--reference", "--reference-if-able")
        + ("--separate-git-dir", "--jobs", "--shallow-since", "--shallow-exclude")
        + ("--server-option", "--filter", "--bundle-uri", "--revision"),
        "obj",
    ),
    "fetch": (
        ("--depth", "--deepen", "--jobs", "--shallow-since", "--shallow-exclude")
        + ("--server-option", "--negotiation-tip", "--filter", "--submodule-prefix"),
        "oj",
    ),
    "ls-remote": (("--server-option", "--sort"), "o"),
    "checkout": ((), "b"),
}
# Those of a clone whose value names a repository, a file or a folder of git.
GIT_PLACES = ("--reference", "--reference-if-able", "--bundle-uri", "--separate-git-dir")
# Those with which git moves or writes a branch of this clone, or stages a file.
GIT_MOVES: dict[str, Options] = {
    "fetch": (("--update-head-ok", "--refmap", "--stdin", "--set-upstream"), "u"),
    "worktree": ((), "B"),
    "restore": (("--staged",), "S"),
    "branch": (
        ("--force", "--delete", "--move", "--copy", "--set-upstream-to", "--unset-upstream")
        + ("--edit-description",),
        "fDdmMcCu",
    ),
    "checkout": (("--orphan", "--merge", "--conflict", "--patch"), "Bmp"),
    "switch": (("--force-create", "--orphan", "--merge", "--conflict"), "Cm"),
}
GIT_REMOTE_READS = frozenset({"show", "get-url"})
GIT_STASH_READS = frozenset({"list", "show", "push"})
GIT_REACHES = frozenset({"clone", "fetch", "ls-remote"})
# The remote that a clone names, and an address on GitHub.
ORIGIN = "origin"
GITHUB = "https://github.com/"

GH_READS = frozenset(
    [("pr", "view"), ("pr", "diff"), ("pr", "checks"), ("pr", "list"), ("issue", "view")]
    + [("issue", "list"), ("run", "view"), ("run", "list"), ("repo", "view")]
    + [("release", "view"), ("release", "list")]
)
# The options of `gh api` that take the next word as their value, given apart, and its letters.
GH_VALUES = ("--jq", "--template", "--preview", "--header", "--cache", "--hostname", "--method") + (
    "--field",
    "--raw-field",
    "--input",
)
GH_LETTERS = "XfFHpqt"

# What a quoted character stands as in a word's shape, and no quote and no letters.
QUOTED = "a"
UNQUOTED = ""
NO_LETTERS = ""
# A word of a simple command with whether the shell would expand it, and the command.
Simple = list[tuple[str, bool]]


class RefusedError(Exception):
    """A call that the guard refuses, with the reason."""


def refuse(why: str) -> NoReturn:
    raise RefusedError(why)


class Word:
    """A word of a command as it is read."""

    # Its text, with its quotes taken off.
    text = ""
    # Its unquoted characters, with each quoted one as `QUOTED`.
    shape = ""
    # The unquoted `~` or `=` that it starts with.
    lead = ""
    started = False
    quoted = False
    pattern = False
    # Whether it names the file of a redirection.
    target = False

    def add(self, text: str) -> None:
        """Add a quoted character, or none for the quotes alone."""
        self.text += text
        self.shape += QUOTED * len(text)
        self.started = self.quoted = True

    def expands(self) -> bool:
        """Whether the shell would expand it, as a pattern or as braces, which expand only with a
        comma or a range; a lone bracket is a word. A brace inside braces counts."""
        inside = self.shape.partition("{")[2].rpartition("}")[0]
        found = self.pattern or "," in inside or ".." in inside
        return found and self.text != "["

    def end(self, simple: Simple) -> None:
        """Check the file of a redirection, or add any other word to its command."""
        if self.lead == "~":
            refuse("a plain command writes a path in full, with no ~")
        if self.lead == "=" and self.text != "=":
            refuse("a plain command starts no word with =")
        if not self.target:
            simple.append((self.text, self.expands()))
        elif self.expands():
            refuse("a pattern that the shell would expand; quote it, or use Glob")
        elif any(part in self.text for part in CONNECTIONS):
            refuse("a redirection reaches the network")


def control(char: str) -> bool:
    """Whether it is a control character, but for a tab and a line feed."""
    return (char < " " or char == "\x7f") and char not in ("\t", "\n")


def ended(simple: Simple, word: Word, redirected: bool) -> Simple:
    """A simple command at its end, where the word after it has not started."""
    if word.target:
        refuse("a redirection names no file")
    if redirected and not simple:
        refuse("a plain command names a program")
    return simple


def split(text: str) -> list[Simple]:
    """The simple commands of a command, read as bash reads a plain one."""
    simples: list[Simple] = []
    simple: Simple = []
    word, quote, redirected, at = Word(), UNQUOTED, False, 0
    while at < len(text):
        char, after = text[at], text[at + 1 : at + 2]
        at += 1
        if quote == "'":
            if char == quote:
                quote = UNQUOTED
            else:
                word.add(char)
        elif control(char):
            refuse("a plain command holds no control character but a tab")
        elif char in "$`":
            refuse("a plain command holds no variable, substitution or expansion")
        elif quote != UNQUOTED:
            if char == quote:
                quote = UNQUOTED
            elif char == "\\" and after == "\n":
                at += 1
            elif char == "\\" and after in ('"', "\\"):
                word.add(after)
                at += 1
            else:
                word.add(char)
        elif char == "\\":
            if after == "\n":
                refuse("a plain command continues no line with a backslash")
            if control(after or char):
                refuse("a plain command holds no control character but a tab")
            # A backslash at the end of the command stays a word, as in bash.
            word.add(after or char)
            at += 1
        elif char in "'\"":
            quote = char
            word.add("")
        elif char == "#" and not word.started:
            at += len(text[at:].partition("\n")[0])
        elif char in " \t\n;|&<>()":
            if char in ("<", ">"):
                if word.target:
                    refuse("a redirection names one file")
                if not word.quoted and word.text.isascii() and word.text.isdigit():
                    if len(word.text) > 1:
                        refuse("a file is named by one digit before a redirection")
                    word = Word()
                if not word.quoted and word.text[:1] == "{" and word.text[-1:] == "}":
                    refuse("a plain command names no file descriptor")
            if word.started:
                word.end(simple)
                word = Word()
            if char in ("(", ")"):
                refuse("a plain command opens no subshell")
            if char in ("<", ">"):
                if after in ("<", "("):
                    refuse("a plain command has no here-document or substitution")
                if char == "<" and after == ">":
                    refuse("a plain command opens no file for reading and writing")
                if after in (">", "&"):
                    at += 1
                word.target = redirected = True
            elif char == "&" and after == ">":
                refuse("a plain command redirects by > or >>, not &>")
            elif char == "&" and after != "&":
                refuse("a plain command runs nothing in the background")
            elif char not in (" ", "\t"):
                if after == char and char in ("|", "&"):
                    at += 1
                simples.append(ended(simple, word, redirected))
                simple, redirected = [], False
            if word.target and text[at : at + 1] in ("!", "|"):
                refuse("a plain command writes a file only by > or >>")
        else:
            if not word.started and char in ("~", "="):
                word.lead = char
            if char == "~" and word.shape[-1:] in ("=", ":"):
                refuse("a plain command writes a path in full, with no ~")
            word.text += char
            word.shape += char
            word.started = True
            word.pattern = word.pattern or char in "*?["
    if quote != UNQUOTED:
        refuse("cannot split the command into words: a quote is not closed")
    if word.started:
        word.end(simple)
        word = Word()
    simples.append(ended(simple, word, redirected))
    return simples


def run(words: list[str], patterns: list[bool]) -> None:
    """Judge a simple command by its words and whether the shell would expand each."""
    name, rest = words[0], words[1:]
    if patterns[0] or "=" in name.split("/")[0]:
        refuse("a plain command starts with the name of a program")
    if "\\" in name:
        refuse("a program is named with no backslash")
    program = posixpath.basename(name)
    if program not in PROGRAMS:
        refuse(program + " is not among the programs that a reviewer runs")
    if "/" in name and program not in BY_PATH:
        refuse(program + " runs here by its name alone, not by a path")
    if any(patterns):
        refuse("a pattern that the shell would expand; quote it, or use Glob")
    judge = JUDGES.get(program)
    if judge:
        judge(rest)


def names(option: str, given: str, least: int) -> bool:
    """Whether a word gives a long option, which a program also takes cut short, as far as
    `least` characters, its dashes among them."""
    return len(given) >= least and option.startswith(given)


def find(rest: list[str]) -> None:
    if FIND_RUNS & set(rest):
        refuse("find runs a command that the guard cannot read")


def rg(rest: list[str]) -> None:
    if RG_RUNS & {word.split("=")[0] for word in rest}:
        refuse("rg runs a command with --pre or --hostname-bin")


def sort(rest: list[str]) -> None:
    if any(names("--compress-program", word.split("=")[0], 4) for word in rest):
        refuse("sort --compress-program runs a command")


def shell(program: str, rest: list[str]) -> None:
    script = (rest or ["-"])[0]
    if script.startswith(("-", "+")) or device(script):
        refuse(program + " here runs only a script, named first")
    if not script.startswith("/"):
        refuse(program + " runs a script named by its full path")
    if not posixpath.normpath(script).endswith(VERIFY):
        refuse(program + " runs only scripts/verify-openspec.sh, by its full path")


def device(path: str) -> bool:
    """Whether a script given by this path may be a device, such as standard input. A script is
    named by its full path, since the hook cannot know the folder that the shell is in, which a
    `cd` of an earlier call may have chosen."""
    return posixpath.normpath(path).startswith(DEVICES) or os.path.realpath(path).startswith(
        DEVICES
    )


def word_at(words: list[str], at: int) -> str:
    """The word at this place, or an empty one past the last."""
    return words[at] if at < len(words) else ""


def python(rest: list[str]) -> None:
    """Judge Python's options up to its script, its module or its code."""
    at = 0
    while word_at(rest, at).startswith("-") and rest[at] != "-":
        flag = rest[at]
        at += 1
        if flag in PYTHON_TELLS:
            return
        if flag.startswith("--"):
            refuse("python with the option " + flag)
        for spot, letter in enumerate(flag, 1):
            value = flag[spot:]
            if letter == "m":
                module([value, *rest[at:]] if value else rest[at:])
                return
            if letter == "c":
                return
            if letter == "i":
                refuse("python -i reads code from standard input")
            if letter in PYTHON_VALUES:
                at += not value
                break
    script = (rest[at:] or ["-"])[0]
    if script == "-" or device(script):
        refuse("python here runs a script, a module or code, not standard input")
    if not script.startswith("/"):
        refuse("python runs a script named by its full path")
    *folders, name = posixpath.normpath(script).split("/")
    if name.split(".")[0] in INSTALLERS:
        refuse("python runs no installer by its path")
    if (
        folders[-1] not in SCRIPTS
        or PACKAGES & set(folders)
        or not name.endswith(".py")
        or name.startswith("__")
    ):
        refuse("python runs only a .py script of a scripts or tests folder")


def module(words: list[str]) -> None:
    """Judge a module that Python runs by -m, with its arguments."""
    name = word_at(words, 0)
    if name not in MODULES:
        refuse("python -m " + name + " is not among the modules that a reviewer runs")
    judge = JUDGES.get(name)
    if judge:
        judge(words[1:])


def pytest(rest: list[str]) -> None:
    for at, word in enumerate(rest, 1):
        if word.startswith("@"):
            refuse("pytest reads no arguments from a file")
        option = word.split("=")[0]
        if option in PYTEST_LOOSENS:
            refuse("pytest with " + option + " sends, loosens or reads what it runs")
        if option == "--pythonwarnings":
            refuse("pytest takes no warning filter, which can load a module")
        if short(word):
            for spot, letter in enumerate(word, 1):
                if letter in PYTEST_LETTERS:
                    refuse("pytest with -" + letter + " loosens what it runs")
                if letter == "W":
                    refuse("pytest takes no warning filter, which can load a module")
                if letter == "p" and not (word[spot:] or word_at(rest, at)).startswith("no:"):
                    refuse("pytest loads a plugin only to turn one off, by -p no:")
                if letter in PYTEST_VALUES:
                    break


def mypy(rest: list[str]) -> None:
    for word in rest:
        if word.startswith("@"):
            refuse("mypy reads no arguments from a file")
        option = word.split("=")[0]
        if names("--install-types", option, 5):
            refuse("mypy --install-types installs from elsewhere")
        if names("--config-file", option, 5):
            refuse("mypy reads no settings that the command names")


def short(word: str) -> bool:
    """Whether a word gives options by single letters."""
    return word.startswith("-") and not word.startswith("--")


def among(options: tuple[str, ...], word: str) -> bool:
    """Whether a word gives one of these long options of git, cut short or not."""
    given = word.split("=")[0]
    return word != "--" and any(names(option, given, 2) for option in options)


def git(rest: list[str]) -> None:
    at = 0
    while word_at(rest, at).startswith("-"):
        flag = rest[at]
        if flag in GIT_FOLDERS:
            at += 1
        elif flag not in GIT_GLOBAL and not flag.startswith(GIT_FOLDER_IS):
            refuse("git with the option " + flag)
        at += 1
    verb, following = word_at(rest, at), rest[at + 1 :]
    if not verb:
        if GIT_TELLS & set(rest):
            return
        refuse("git names no command")
    if verb not in GIT_READS:
        refuse("git " + verb + " is not a review")
    for flag in following:
        git_option(verb, flag)
    named = positionals(verb, following)
    if verb == "remote":
        if named and named[0] not in GIT_REMOTE_READS:
            refuse("git remote only lists, shows and gives a URL")
        if not all(github(word) for word in named[1:]):
            refuse("git remote reaches only GitHub, by " + GITHUB)
    if verb == "stash" and named and named[0] not in GIT_STASH_READS:
        refuse("git stash only lists, shows and pushes")
    pathed = "--" in following or any(word.startswith("--pathspec") for word in following)
    if verb == "checkout" and (pathed or len(named) > 1):
        refuse("git checkout of a path stages a file")
    if verb in GIT_REACHES and not reaches_github(verb, following, named):
        refuse("git " + verb + " reaches only GitHub, by " + GITHUB)


def git_option(verb: str, flag: str) -> None:
    """Refuse an option with which git runs a command, moves or writes a branch of the clone,
    or stages a file, and a fetch's refspec that writes a branch."""
    runs, running = GIT_RUNS.get(verb, NO_OPTIONS)
    moves, moving = GIT_MOVES.get(verb, NO_OPTIONS)
    ran = "git " + verb + " with " + flag + " can run a command"
    moved = "git " + verb + " with " + flag + " moves a branch or stages a file"
    if verb == "fetch":
        moved = "git fetch writes no branch of this clone"
        if not flag.startswith("-") and ":" in flag and "://" not in flag:
            refuse(moved)
    if among(runs, flag):
        refuse(ran)
    if among(moves, flag):
        refuse(moved)
    if short(flag):
        for letter in flag:
            if letter in running:
                refuse(ran)
            if letter in moving:
                refuse(moved)
            if letter in GIT_VALUES.get(verb, NO_LETTERS):
                return


def positionals(verb: str, following: list[str]) -> list[str]:
    """The words that are no option and no value of one, as git reads them."""
    long, letters = GIT_TAKES.get(verb, NO_OPTIONS)
    named: list[str] = []
    at = 0
    while at < len(following):
        word = following[at]
        at += 1
        if word == "--":
            return named + following[at:]
        if short(word):
            for spot, letter in enumerate(word, 1):
                if letter in letters:
                    at += spot == len(word)
                    break
        elif word.startswith("--"):
            at += "=" not in word and among(long, word)
        else:
            named.append(word)
    return named


def github(word: str) -> bool:
    """Whether a word is the remote that the clone names, or an address on GitHub."""
    return word == ORIGIN or word.startswith(GITHUB)


def reaches_github(verb: str, following: list[str], named: list[str]) -> bool:
    """Whether a clone, a fetch or a list of refs reaches GitHub alone: the repository first, by
    an address on GitHub or the remote origin, and of a clone its own folder last."""
    first = word_at(named, 0) or ORIGIN
    if verb == "clone":
        if not first.startswith(GITHUB) or len(named) > 2:
            return False
        if following[-1] == named[-1]:
            following = following[:-1]
    if not github(first):
        return False
    for at, word in enumerate(following, 1):
        if verb == "fetch" and (among(("--multiple",), word) or short(word) and "m" in word):
            return False
        _, equals, value = word.partition("=")
        if among(GIT_PLACES, word):
            if not (value if equals else word_at(following, at)).startswith(GITHUB):
                return False
        value = value if equals else word
        elsewhere = "://" in value or value.startswith(("/", ".", "~"))
        if elsewhere and not value.startswith(GITHUB):
            return False
    return True


def gh(rest: list[str]) -> None:
    if tuple(rest[:2]) in GH_READS:
        return
    if rest[:1] != ["api"]:
        refuse("only gh api, and gh views of pull requests, issues, runs and releases")
    if any("://" in word or names("--hostname", word.split("=")[0], 4) for word in rest):
        refuse("gh api reaches only GitHub, by a relative endpoint")
    method, fields, at = "", False, 1
    while at < len(rest):
        flag = rest[at]
        at += 1
        option, equals, value = flag.partition("=")
        if [part for part in flag.split("?")[0].split("/") if part] == ["graphql"]:
            refuse("gh api graphql")
        if flag.startswith("--"):
            if names("--input", option, 4):
                refuse("gh api with --input writes")
            value = value if equals else word_at(rest, at)
            if names("--method", option, 4):
                method = value
            if names("--field", option, 3) or names("--raw-field", option, 3):
                fields = True
            if names("--field", option, 3) and "=@" in value:
                refuse("gh api sends no file")
            at += not equals and any(names(taking, option, 4) for taking in GH_VALUES)
        elif flag.startswith("-"):
            for spot, letter in enumerate(flag, 1):
                value = flag[spot:]
                given = value or word_at(rest, at)
                if letter == "X":
                    method = given
                if letter in ("f", "F"):
                    fields = True
                if letter == "F" and "=@" in given:
                    refuse("gh api sends no file")
                if letter in GH_LETTERS:
                    at += not value
                    break
    if method.upper() != "GET" and (method or fields):
        refuse("gh api with the method " + repr(method or "POST"))


# What judges the words after each program that takes more than its name to pass.
JUDGES: dict[str, Callable[[list[str]], None]] = {
    "find": find,
    "rg": rg,
    "sort": sort,
    "python": python,
    "python3": python,
    "pytest": pytest,
    "mypy": mypy,
    "sh": partial(shell, "sh"),
    "bash": partial(shell, "bash"),
    "git": git,
    "gh": gh,
}


def judge_call(tool: str, given: dict[str, Any]) -> None:
    """Judge a reviewer's call of a tool, with the input that it gives."""
    if tool in TOOLS:
        return
    if tool == "Skill":
        if given.get("skill") not in SKILLS:
            refuse(
                "a reviewer loads only simplify, security-review, code-review and review-brief,"
                " not " + repr(given.get("skill"))
            )
        return
    if tool != "Bash":
        refuse(
            "a reviewer uses only Read, Grep, Glob, Skill, Bash and SubagentHandback, not " + tool
        )
    command = given["command"]
    if not isinstance(command, str):
        refuse("the call gives no command")
    if given.get("run_in_background"):
        refuse("a reviewer runs nothing in the background")
    for simple in split(command):
        if simple:
            run([word for word, _ in simple], [pattern for _, pattern in simple])


def main() -> int:
    told = ""
    try:
        call = json.loads(sys.stdin.buffer.read())
        if call.get("agent_type") != REVIEWER:
            return 0
        if call["tool_name"] == "Bash":
            told = ", in the command " + repr(call["tool_input"]["command"])
        judge_call(call["tool_name"], call["tool_input"])
    except RefusedError as refused:
        print(f"reviewer guard: {refused}{told}", file=sys.stderr)
        return REFUSED
    except (ValueError, LookupError, TypeError, AttributeError):
        print("reviewer guard: cannot read the call", file=sys.stderr)
        return REFUSED
    return 0


if __name__ == "__main__":
    sys.exit(main())
