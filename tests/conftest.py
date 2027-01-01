"""What every test here runs under: an environment without the session's git variables, the same
hard surroundings on every machine, one module for each script under both of its names, a guard
that fails a test which reaches for the network, the Hypothesis profile that CI loads, and, for a
process that runs a mutant's tests, a temporary folder, the name of the test that fails, a bound
on its memory and no core dump.

R325 and R326 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and
DR-329 give what this file holds. From `pytest_configure` on, the socket module's calls
that open a connection, send to an address or look up a host raise `NetworkRefusedError` and
record what they were given, and each phase of a test that made one fails, naming each
address or host, even where the code under test caught the error, as a client that retries
on `OSError` does. The guard sees only this process: CI runs the tests in a network
namespace of their own, which holds the processes that they start too (DR-329).

Hypothesis registers a profile named `ci` itself, which derandomises every property-based
test and keeps no database of examples. This file loads it where the variable `CI` is
`true`, as GitHub sets it, and Hypothesis's default profile elsewhere, whatever else
Hypothesis reads to guess that it runs in CI (R326).

R332 and DR-341 give why no test gets a variable whose name begins with `GIT_` from the session
that runs it: one such as `GIT_INDEX_FILE`, which git gives a hook, names a repository or an
index of a person's own, to which a test's git would write.

R339, design decision 31 and DR-355 give the hard surroundings. As a session starts, before
pytest reads a test's file, this process gets them in place of what the session holds of them, and
each process that a test starts with its environment gets them too, so that a test or a script that
rests on its machine fails where it is written. The option `--plain-surroundings` turns them off.

R330, design decision 28, DR-335 and DR-336 give what this file does for mutmut, which runs these
tests from a copy of the repository, in a process of its own for each mutant. A test imports
a script by its bare name, such as `wording`, while mutmut switches a mutant on only in the
module that the script's path names, `scripts.wording`, so the bare name gives that module
here, in every run. A process that runs a mutant's tests uses a temporary folder of its own,
below the one that the gate gives mutmut's run, so that it neither spends its time limit on
removing what other sessions left nor meets another mutant's process there. It names the test
that fails, for the gate to run that test again with no mutant on. And it stops once it holds
more memory than MEMORY_BOUND above what it held when its session started, and leaves a file that
says so. It writes no core dump, so that it ends as soon as a signal stops it (DR-342).
"""

from __future__ import annotations

import importlib
import os
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Generator, Mapping, MutableMapping
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from pathlib import Path
from time import sleep
from types import ModuleType
from typing import Any, NoReturn

import pytest
from hypothesis import settings

# pytest loads this file before it reads a test's file, which could keep the environment.
for variable in [name for name in os.environ if name.startswith("GIT_")]:
    del os.environ[variable]

# The option of pytest's that turns the surroundings below off, and what the last line of a run
# says of them: of one with that option, and of one that failed in them.
PLAIN = "--plain-surroundings"
NONE_OF_THEM = (
    f"{PLAIN}: these tests had none of the hard surroundings, though a pytest that a test starts"
    " still gives them, so this run does not count as the check before a merge."
)
ALL_OF_THEM = (
    "These tests ran in hard surroundings, such as a git whose messages have capital vowels. Run"
    f" one that fails with {PLAIN} too: if it passes, it rests on its machine, so mend it."
)

# The name of the folder that holds the temporary folder of each test, a proxy at an address where
# nothing listens, and each variable that has the same value in every run. No space stands before
# the name's `$`: of two such paths with no quotes in one command, a shell would read the last as
# one at the root of the disk, since it finds no value for `$x`.
AWKWARD = "it's \u00f8$x"
PROXY = "http://user:secret@127.0.0.1:9"
GIVEN = {
    **dict.fromkeys(("CLAUDECODE", "CLICOLOR_FORCE", "FORCE_COLOR", "PYTHON_COLORS"), "1"),
    **dict.fromkeys(("ALL_PROXY", "HTTP_PROXY", "HTTPS_PROXY"), PROXY),
    **dict.fromkeys(("all_proxy", "http_proxy", "https_proxy"), PROXY),
}

# The stand-in for git. It takes its own folder off PATH and runs git by its whole path, so that
# another `git` before or after it on PATH does not call it back, and gives git's message with
# each vowel as a capital and a letter beyond ASCII at each line's end. CI's log would give an
# accent in place of a capital as a code point, which nobody reads (R278). `sed` reads the message
# as bytes, since it can stop at one that is no text in the session's language.
STAND_IN = """#!/bin/sh
own=@OWN@
rest=:$PATH:
case $rest in
*:"$own":*)
  PATH=${rest%%:"$own":*}:${rest#*:"$own":}
  PATH=${PATH#:}
  PATH=${PATH%:}
  ;;
esac
exec 3>&1
said=$(@GIT@ "$@" 2>&1 >&3 3>&-)
status=$?
[ -z "$said" ] ||
  printf '%s\\n' "$said" | LC_ALL=C sed 'y/aeiouy/AEIOUY/;s/$/ \u00f8/' >&2
exit "$status"
"""


# The stand-in for diff, a Python of its own that runs diff by its whole path, with its own folder
# off PATH, and writes each name in the lines that name a file, where it holds a sign that a shell
# reads, in quotes, as the `diff` of CI's runner does and GNU diffutils 3.10 does not: such a line
# of CI's on pull request 128 read `Only in '<folder>/a': UPSTREAM.lock`, and on pull request 174
# `Only in "'given'": f`. The lines of the files' own text are left alone, and so is the whole of
# what diff writes where an option has it write their text in a form of its own, in which a line
# of it could read as one that names files. It keeps the descriptors that it is given, which bash
# gives diff for each `<(...)`, runs diff by its name, which its messages give, and ends as a
# shell gives a diff that a signal ended, or whose reader stopped reading.
DIFF_STAND_IN = """#!/bin/sh
exec @COMMAND@ "$@"
"""
DIFF_WORDS = r"""
import os, re, signal, subprocess, sys

own, diff, *given = sys.argv[1:]
os.environ["PATH"] = os.pathsep.join(
    entry for entry in os.environ.get("PATH", "").split(os.pathsep) if entry and entry != own
)
done = subprocess.run(["diff", *given], executable=diff, stdout=subprocess.PIPE, close_fds=False)
# A name that GNU's diff writes as it is: `~` and `#` only past its first character.
PLAIN = re.compile(r"([A-Za-z0-9_./+,:@%=^-][A-Za-z0-9_./+,:@%=^~#-]*)?")
# The options with which diff writes the files' text in a form of its own: -D, the formats of
# lines and groups, side by side, and the scripts of ed and RCS; short ones may stand together.
OWN_FORM = re.compile(
    r"--(ifdef|side-by-side|ed|forward-ed|rcs|(old|new|unchanged|changed)?-?(line|group)-format)"
    r"\b|-[^-]*[Dyefn]"
)
FORMS = [
    re.compile(form)
    for form in (
        r"(Only in )(.+)(: )(.+)",
        r"(Common subdirectories: )(.+)( and )(.+)",
        r"(Files )(.+)( and )(.+)( differ)",
        r"(Binary files )(.+)( and )(.+)( differ)",
    )
]


def quoted(name):
    if PLAIN.fullmatch(name):
        return name
    if "'" in name and not re.search(r'[$`\\!"]', name):
        return '"' + name + '"'
    return "'" + name.replace("'", "'\\''") + "'"


def worded(line):
    for form in FORMS:
        found = form.fullmatch(line)
        if found:
            parts = list(found.groups())
            parts[1], parts[3] = quoted(parts[1]), quoted(parts[3])
            return "".join(parts)
    return line


text = done.stdout.decode("utf-8", "surrogateescape")
options = given[: given.index("--")] if "--" in given else given
if any(OWN_FORM.match(option) for option in options):
    out = text
else:
    out = "\n".join(worded(line) for line in text.split("\n"))
try:
    sys.stdout.buffer.write(out.encode("utf-8", "surrogateescape"))
    sys.stdout.buffer.flush()
except BrokenPipeError:
    # A reader that stopped reading ends it as it ends diff, with nothing more written.
    os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    sys.exit(128 + signal.SIGPIPE)
# A diff that a signal ended ends it with the status that a shell gives such a program.
sys.exit(128 - done.returncode if done.returncode < 0 else done.returncode)
"""


def writes_names_bare(diff: str) -> bool:
    """Whether this diff writes a name that holds a space as it is, as GNU diffutils 3.10 does,
    where CI's newer diff puts it in quotes, and a stand-in over it would quote it twice."""
    with tempfile.TemporaryDirectory() as own:
        (Path(own) / "a b").mkdir()
        (Path(own) / "a b" / "f").write_bytes(b"")
        (Path(own) / "c").mkdir()
        said = subprocess.run(
            [diff, "-r", "a b", "c"], cwd=own, capture_output=True, text=True, check=False
        )
    return said.stdout == "Only in a b: f\n"


def word_diff_otherwise(folder: Path, diff: str, python: str) -> None:
    """Write the stand-in for this diff into this folder, run by this Python."""
    command = shlex.join([python, "-I", "-c", DIFF_WORDS, str(folder), diff])
    text = DIFF_STAND_IN.replace("@COMMAND@", command)
    (folder / "diff").write_text(text, encoding="utf-8")
    (folder / "diff").chmod(0o755)


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(PLAIN, action="store_true", help="give the tests none of the surroundings")


def is_taken(name: str) -> bool:
    """Whether no test gets a variable of the session's with this name, one that colours what a
    program writes, names a proxy or names Claude Code."""
    return any(word in name.upper() for word in ("CLAUDE", "COLOR", "PROXY"))


def word_git_otherwise(folder: Path, git: str) -> None:
    """Write the stand-in for this git into this folder."""
    text = STAND_IN.replace("@OWN@", shlex.quote(str(folder))).replace("@GIT@", shlex.quote(git))
    (folder / "git").write_text(text, encoding="utf-8")
    (folder / "git").chmod(0o755)


def surround(config: pytest.Config) -> None:
    """Give this process the surroundings until its session ends, or, with PLAIN, none of them."""
    patch = pytest.MonkeyPatch()
    config.add_cleanup(patch.undo)
    for name in [name for name in os.environ if is_taken(name)]:
        patch.delenv(name)
    if config.getoption(PLAIN):
        if PLAIN not in config.invocation_params.args:
            raise pytest.UsageError(
                f"{PLAIN} counts on pytest's command line alone, not in a settings file or in"
                " PYTEST_ADDOPTS, where it would turn the surroundings off unseen"
            )
        config.add_cleanup(lambda: config.get_terminal_writer().line(NONE_OF_THEM))
        return
    for name, value in GIVEN.items():
        patch.setenv(name, value)
    # pytest has chosen its own colour by now, and would ask for the tests' in what it writes of a
    # failure from here on, whatever `--color` says.
    patch.setattr("_pytest._io.terminalwriter.should_do_markup", lambda file: False)
    # pytest keeps this for plugins that need a folder before a test asks for one. The hard name
    # lies in the folder that pytest makes for this run, which the person alone can read and pytest
    # clears: a shell that misreads the path, at one of its signs, then names a place that no other
    # user can fill, as a name in the system's own temporary folder would let one (T371).
    folders: pytest.TempPathFactory = config._tmp_path_factory  # type: ignore[attr-defined]
    hard = folders.getbasetemp() / AWKWARD
    hard.mkdir()
    patch.setattr(folders, "_basetemp", hard)
    for name in ("CLAUDE_CONFIG_DIR", "CLAUDE_PROJECT_DIR"):
        patch.setenv(name, str(folders.mktemp("claude")))
    # A shell script is no program on Windows, which also asks for a right to make a link.
    if sys.platform != "win32":
        git, diff = shutil.which("git"), shutil.which("diff")
        if git is not None or diff is not None:
            programs = folders.mktemp("programs")
            if git is not None:
                word_git_otherwise(programs, git)
            # Where the machine's diff quotes names already, as CI's does, it is left as it is.
            if diff is not None and writes_names_bare(diff):
                word_diff_otherwise(programs, diff, sys.executable)
            patch.setenv("PATH", str(programs), prepend=os.pathsep)
        # The Python that a test starts, by a link to the folder that it is installed in, so that
        # its path holds the same signs. A pytest that a test starts would look for tests through
        # the link, and run the installed Python's own, but for the dot that its name starts with.
        python = hard / ".python"
        python.symlink_to(Path(sys.executable).parents[1])
        patch.setattr(sys, "executable", str(python.joinpath(*Path(sys.executable).parts[-2:])))
    # Windows reads the last two. Python keeps the folder that it found first.
    for name in ("TMPDIR", "TEMP", "TMP"):
        patch.setenv(name, str(hard))
    patch.setattr(tempfile, "tempdir", None)


def pytest_sessionfinish(session: pytest.Session) -> None:
    # pytest counts a file that it cannot read among them.
    if session.testsfailed and not session.config.getoption(PLAIN):
        writer = session.config.get_terminal_writer()
        session.config.add_cleanup(lambda: writer.line(ALL_OF_THEM))


# The folder of each script, and of each module of the walking skeleton, by its bare name.
FOLDERS = {
    path.stem: folder
    for folder in ("scripts", "skeleton")
    for path in (Path(__file__).resolve().parents[1] / folder).glob("*.py")
}


class ByFolder(MetaPathFinder, Loader):
    """Gives a script that is imported by its bare name the module of its folder's name."""

    def find_spec(
        self, fullname: str, path: object, target: ModuleType | None = None
    ) -> ModuleSpec | None:
        return ModuleSpec(fullname, self) if fullname in FOLDERS else None

    def exec_module(self, module: ModuleType) -> None:
        # What `import` gives is what stands in `sys.modules` once this returns.
        name = module.__name__
        sys.modules[name] = importlib.import_module(f"{FOLDERS[name]}.{name}")


sys.meta_path.insert(0, ByFolder())


class NetworkRefusedError(OSError):
    """What the guard raises in place of a connection, a send or a lookup."""


# What the guard refused since the last phase of a test was reported.
REFUSED: list[str] = []


def named(address: object) -> str:
    """An address as a reader names it: a host and its port, with an IPv6 host in brackets,
    or the address as it is."""
    if isinstance(address, tuple) and len(address) >= 2:
        host, port = address[0], address[1]
        return f"[{host}]:{port}" if ":" in str(host) else f"{host}:{port}"
    return str(address)


def refuse(what: str) -> NoReturn:
    REFUSED.append(what)
    raise NetworkRefusedError(f"no test may reach the network, and this one {what}")


def connects(self: socket.socket, address: Any) -> NoReturn:
    refuse(f"connects to {named(address)}")


def sendto(self: socket.socket, data: Any, *rest: Any) -> NoReturn:
    # `sendto(data, address)` or `sendto(data, flags, address)`: the address comes last.
    refuse(f"sends to {named(rest[-1])}")


def sendmsg(self: socket.socket, buffers: Any, *rest: Any) -> int:
    # `sendmsg(buffers, ancdata, flags, address)`: with no address, or None, a socket sends
    # only where it is connected, which `connect` refuses, as to the other of a pair.
    if len(rest) >= 3 and rest[2] is not None:
        refuse(f"sends to {named(rest[2])}")
    # A socket has no `sendmsg` on Windows, where nothing calls this one.
    return super(socket.socket, self).sendmsg(buffers, *rest)  # type: ignore[misc,no-any-return,unused-ignore]


def looks_up(*given: Any, **options: Any) -> NoReturn:
    # The host or the address comes first, and `getaddrinfo` takes it by its name too.
    refuse(f"looks up {named(given[0] if given else options.get('host'))}")


# Each call that the guard takes the place of, by what holds it and its name. A TLS socket
# connects through `socket.socket.connect`, and `socket.create_connection` and every client
# of the standard library look the host up first.
GUARDS: tuple[tuple[object, str, Callable[..., Any]], ...] = (
    (socket.socket, "connect", connects),
    (socket.socket, "connect_ex", connects),
    (socket.socket, "sendto", sendto),
    (socket.socket, "sendmsg", sendmsg),
    (socket, "getaddrinfo", looks_up),
    (socket, "gethostbyname", looks_up),
    (socket, "gethostbyname_ex", looks_up),
    (socket, "gethostbyaddr", looks_up),
    (socket, "getnameinfo", looks_up),
)


def pytest_configure(config: pytest.Config) -> None:
    for owner, name, guard in GUARDS:
        setattr(owner, name, guard)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Fails each phase of a test that reached for the network, after each plugin registered
    before this file, such as the one that marks a test expected to fail, and each registered
    after it whose wrapper is not `tryfirst` too, has made its report, and takes that
    mark off the report, since pytest counts no failure that keeps it in its exit code. What
    a test reached is named beside the reason that it failed for, where it failed already."""
    report = yield
    refused = list(REFUSED)
    REFUSED.clear()
    if refused:
        message = "\n".join(
            f"No test may reach the network, and this one {what}." for what in refused
        )
        vars(report).pop("wasxfail", None)
        if report.failed:
            report.sections.append(("the network", message))
        else:
            report.outcome = "failed"
            report.longrepr = message
    return report


def hypothesis_profile(environ: Mapping[str, str]) -> str:
    """The Hypothesis profile that the tests load: `ci` where `CI` is `true`, and the
    default profile elsewhere."""
    return "ci" if environ.get("CI") == "true" else "default"


settings.load_profile(hypothesis_profile(os.environ))


def mutant_on(environ: Mapping[str, str]) -> str:
    """The name of the mutant whose tests this process runs, from the variable that mutmut sets,
    or nothing where it runs none, as in mutmut's own first runs, which another word marks."""
    name = environ.get("MUTANT_UNDER_TEST", "")
    return name if "__mutmut_" in name else ""


# Read once, as pytest loads this file, before a test could change the variable.
MUTANT = mutant_on(os.environ)

# The folder in which a mutant's process says for the gate what caught the mutant, which the gate
# makes in the copy of the repository from which mutmut runs these tests (DR-335).
CAUGHT_BY = Path(__file__).resolve().parents[1] / "caught-by"

# Where pytest makes its temporary folders, in place of the system's folder for them.
TEMPORARY = "PYTEST_DEBUG_TEMPROOT"


def give_a_folder(environ: MutableMapping[str, str]) -> None:
    """Have pytest make its temporary folders in a new one, below the one that the gate gives
    mutmut's run and removes; a run that gives none, as mutmut by hand, keeps pytest's own."""
    if TEMPORARY in environ:
        environ[TEMPORARY] = tempfile.mkdtemp(dir=environ[TEMPORARY])


# How much memory a process that runs a mutant's tests may take beyond what it held when its
# session started, when it already holds what mutmut's own process did.
MEMORY_BOUND = 2 * 1024**3


# The option of Linux's `prctl` that sets whether it writes a core dump of the process.
PR_SET_DUMPABLE = 4


def is_bounded(mutant: str, system: str) -> bool:
    """Whether a process that runs this mutant's tests, if any, is bounded: on Linux alone, whose
    `/proc` gives what a process holds."""
    return system == "linux" and mutant != ""


def resident() -> int:
    """How many bytes of memory this process holds, on Linux, where alone it is asked."""
    pages = Path("/proc/self/statm").read_text(encoding="ascii").split()[1]
    return int(pages) * os.sysconf("SC_PAGE_SIZE")  # type: ignore[attr-defined,no-any-return,unused-ignore]


def stop_past(limit: int) -> None:
    """Stop this process once it holds more than `limit` bytes of memory, by the signal by
    which mutmut stops one whose tests run past its time limit, so that a mutant that takes
    memory without end counts as caught, and leaves the run's other processes theirs. It says so
    in a file first, since mutmut can send that signal to a process that it is not meant for
    (T343). It calls the `sleep` that this file imported, since a test can put its own in the
    place of `time.sleep`, and would record these calls."""
    while resident() <= limit:
        sleep(0.05)
    if CAUGHT_BY.is_dir():
        (CAUGHT_BY / f"{MUTANT}.memory").touch()
    # Windows has no such signal, and this runs on Linux alone.
    os.kill(os.getpid(), signal.SIGXCPU)  # type: ignore[attr-defined,unused-ignore]


def write_no_core() -> None:
    """Have Linux write no core dump of this process, so that it ends as soon as a signal stops it.
    With one it ends only once the dump is in a file, or the machine's crash handler has read it,
    or is done with it where the kernel waits for that, and mutmut counts that time as the tests',
    by which the gate tells the signal of mutmut's time limit from one sent early (DR-342)."""
    # Python can be built without this module, and nothing else in this file needs it.
    import ctypes

    ctypes.CDLL(None).prctl(PR_SET_DUMPABLE, 0)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Names a test that fails in a mutant's process, in a file of the mutant's name. mutmut has
    the process end with the test that caught the mutant, so the last one to fail is named: a
    session that a test starts can name one that is meant to fail before it."""
    if MUTANT and report.failed and CAUGHT_BY.is_dir():
        (CAUGHT_BY / MUTANT).write_text(report.nodeid, encoding="utf-8")


def pytest_sessionstart(session: pytest.Session) -> None:
    if MUTANT:
        give_a_folder(os.environ)
    # In a mutant's process, the folder with the awkward name lies in the mutant's own.
    surround(session.config)
    if is_bounded(MUTANT, sys.platform):
        write_no_core()
        limit = resident() + MEMORY_BOUND
        threading.Thread(target=stop_past, args=(limit,), daemon=True).start()
