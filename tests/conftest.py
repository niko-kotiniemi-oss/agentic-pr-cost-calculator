"""What every test here runs under: an environment without the session's git variables, one
module for each script under both of its names, a guard that fails a test which reaches for the
network, the Hypothesis profile that CI loads, and, for a process that runs a mutant's tests, a
temporary folder, the name of the test that fails, a bound on its memory and no core dump.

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
import signal
import socket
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
    return super(socket.socket, self).sendmsg(buffers, *rest)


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


def is_bounded(mutant: str, system: str) -> bool:
    """Whether a process that runs this mutant's tests, if any, is bounded: on Linux alone, whose
    `/proc` gives what a process holds."""
    return system == "linux" and mutant != ""


def resident() -> int:
    """How many bytes of memory this process holds."""
    pages = Path("/proc/self/statm").read_text(encoding="ascii").split()[1]
    return int(pages) * os.sysconf("SC_PAGE_SIZE")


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
    os.kill(os.getpid(), signal.SIGXCPU)


def write_no_core() -> None:
    """Have this process write no core dump, so that it ends as soon as a signal stops it. With
    one it ends only once Linux has written the dump, or the machine's crash handler has read it,
    and mutmut counts that time as the tests', by which the gate tells the signal of mutmut's time
    limit from one sent early. A handler gets the dump whatever limit a process sets on its size,
    but for a limit of 1, which a process whose hard limit is 0 cannot set."""
    # Windows, where mutmut runs no mutant of these scripts, has no such module.
    import resource

    hard = resource.getrlimit(resource.RLIMIT_CORE)[1]
    if hard != 0:
        resource.setrlimit(resource.RLIMIT_CORE, (1, hard))


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Names a test that fails in a mutant's process, in a file of the mutant's name. mutmut has
    the process end with the test that caught the mutant, so the last one to fail is named: a
    session that a test starts can name one that is meant to fail before it."""
    if MUTANT and report.failed and CAUGHT_BY.is_dir():
        (CAUGHT_BY / MUTANT).write_text(report.nodeid, encoding="utf-8")


def pytest_sessionstart() -> None:
    if MUTANT:
        give_a_folder(os.environ)
    if is_bounded(MUTANT, sys.platform):
        write_no_core()
        limit = resident() + MEMORY_BOUND
        threading.Thread(target=stop_past, args=(limit,), daemon=True).start()
