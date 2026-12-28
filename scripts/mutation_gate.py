"""Run mutmut over the scripts, and fail on each mutant that no test caught.

R330 in `project-standards`, design decision 28 of `add-pr-cost-calculator` and DR-335 give what
it does. A mutant is a script with one small fault that mutmut put into it, which a test catches
by failing on it, or by running past mutmut's time limit or the tests' memory bound. `mutmut run`
exits with 0 whatever its mutants did, so this script reads the results that it wrote for each
file and decides. It fails on each of these, and names it:

- a mutant that no test caught, with what became of it and the change that it makes;
- a test that caught a mutant and also fails with no mutant on, once the gate runs each such
  test again, since what it caught may have survived;
- a function in which mutmut made no mutant and whose `def` line gives no reason as
  `# pragma: no mutate - REASON`;
- a tracked file that a test or a mutant changed in `mutants/`, the copy of the repository in
  which mutmut runs the tests, and a script that changed in the repository while the gate ran.

It names the mutants that the time limit or the memory bound stopped too, without failing on
them. It removes that copy before the run, so that it reads no earlier run's results, and again
when it ends, and it stops where another run of it uses the same clone.

Usage: python scripts/mutation_gate.py [FILE ... [--tests TEST ...]]

Run it at the repository's root, with the scripts to run, such as `scripts/wording.py`, or
with none for every one that mutmut changes. With test files or single tests after `--tests`,
such as `tests/test_glossary.py`, mutmut runs those in place of every test, so that a person can
try the tests of a changed script before a push; such a pass does not stand in for CI's gate,
which runs every test (DR-354). It needs the mutmut and the pytest that the lock installs, on
Linux and on a Mac with Apple silicon alone (DR-334), and imports the standard library only.
Exit 0 when a test caught each mutant, and 1, naming what it found, when not or when it did not
run.
"""

from __future__ import annotations

import ast
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Callable, Collection, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import cpu_count
from pathlib import Path
from typing import Any

from conventions import UnlistedError, in_working_tree, kind_of, printable, tracked_entries

# Where mutmut copies the repository, runs the tests and writes its results, and the folder in
# it where `tests/conftest.py` names the test that caught each mutant, in a file of the mutant's
# name, once the gate has made that folder.
COPY = "mutants"
CAUGHT_BY = f"{COPY}/caught-by"
# The end of the name of the file that a mutant's process leaves there, after the mutant's, where
# it stops itself for the memory that it holds.
PAST_BOUND = ".memory"
# What a process is given in the place of a mutant's name to run the tests as a mutant's does,
# with every script as it is: no mutant has this name.
NO_MUTANT = "none__mutmut_0"
# What a mutant's process exits with where a test caught the mutant: pytest's status for a
# test that failed, and the signal SIGXCPU, by which mutmut stops tests that run past its time
# limit, and the tests' own memory bound a mutant that takes memory without end (DR-336).
FAILED = 1
STOPPED = -24
# By how many seconds the time that mutmut gives for a process that its limit stopped can fall
# short of that limit, since it starts the limit first and reads the clock for the process next,
# and by how many it can go past the limit, since a busy machine takes a while to end a process.
SHORT = 1
LATE = 10
# What became of a mutant whose process exited with another status that mutmut knows. mutmut
# itself counts pytest's internal error as caught (DR-335).
BECAME = {
    None: "was left unchecked",
    0: "survived the tests that ran over it",
    2: "was interrupted",
    3: "ended with pytest's internal error",
    5: "was reached by no test that ran",
    33: "was reached by no test that ran",
    34: "was skipped",
    35: "was found suspicious by mutmut",
    37: "was caught by a type check",
    STOPPED: (
        "was stopped by the signal of mutmut's time limit, but not as that limit passed: mutmut"
        " can send it to another process than the one that it is meant for, and counts the time in"
        " which the run was paused, or the machine asleep, as time that the tests took. So no test"
        " may have caught this mutant: run the gate again"
    ),
}
FORM = "# pragma: no mutate - REASON"
MARK = re.compile(r"# pragma: no mutate - \S")
NOT_HERE = (
    "the gate does not run on Windows or on a Mac with an Intel processor: the lock installs no"
    " mutmut there, since a package that mutmut needs has no wheel for that Mac, and nothing has"
    " tried it on Windows here. CI runs it on Linux for each pull request, and its log shows"
    " what it found, so do not install mutmut another way"
)
NOT_INSTALLED = (
    "no mutmut stands beside this Python. The lock installs it in the environment that the"
    " README's setup makes, by .venv/bin/pip install --require-hashes --only-binary :all: -r"
    " requirements-dev.txt: run the gate with that environment's Python, and do not install"
    " mutmut another way"
)
NO_CLONE = (
    "the gate runs at the root of a clone alone, where .git is a folder: in a linked worktree,"
    " mutmut's copy of .git would share the worktree's index and branch"
)
IN_USE = (
    "another run of the gate uses this clone, and each would remove the other's copy, mutants/:"
    " run it again once the other has ended, with every script that you changed in one command"
)
# What a line of the gate's own keeps of a text beside printable ASCII.
KEPT = " \n"

# The option after which a person names tests, and why the gate does not run with it.
TESTS = "--tests"
NO_SCRIPT = (
    f"{TESTS} names tests for no script: give the scripts that you changed before it, since each"
    " fault of the others that only another test catches would be named too"
)
ASKED_FOR = (
    "test files, or single tests as tests/test_a.py::test_one, by their paths from the"
    " repository's root, once git tracks the file"
)
NO_TEST = f"{TESTS} names no test: give it {ASKED_FOR}"
# What a Python runs in the place of mutmut's program where a person names tests. mutmut takes
# the tests that it runs from its settings in `pyproject.toml` alone, which every test reads too,
# so this gives it others before it starts: the first argument, a list in JSON (A22, DR-354).
NAMED = """
import json, sys
from mutmut.__main__ import cli
from mutmut.configuration import config
config().pytest_add_cli_args_test_selection = json.loads(sys.argv.pop(1))
cli()
"""

# Runs mutmut with these arguments at a folder, by these tests in place of every one where there
# are any, and gives its exit status and what it printed.
Mutmut = Callable[[Sequence[str], Path, Sequence[str]], tuple[int, str]]
# Runs pytest over these tests, options among them, at a folder, and gives the same of it.
Pytest = Callable[[Sequence[str], Path], tuple[int, str]]


class GateError(Exception):
    """Raised, with its reason, where the gate stops before it has results to read."""


def ran(command: Sequence[str | Path], root: Path, **variables: str) -> tuple[int, str]:
    """Run a command at root, with these variables beside this process's own. What it starts by
    name is looked for beside this Python first, so that a test that starts a script as `python3`
    starts one that has the mutmut that each script of the copy imports. pytest makes its
    temporary folders in one that goes when the command ends, rather than beside those of a
    person's own runs, which it would remove (DR-336)."""
    path = os.pathsep.join([str(Path(sys.executable).parent), os.environ["PATH"]])
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run(
            command,
            cwd=root,
            env={**os.environ, "PATH": path, "PYTEST_DEBUG_TEMPROOT": folder, **variables},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    return done.returncode, done.stdout.decode(errors="replace")


def mutmut(arguments: Sequence[str], root: Path, tests: Sequence[str] = ()) -> tuple[int, str]:
    """Run the mutmut that stands beside this Python, where the lock installs it. With tests, a
    Python of its own starts it, which imports nothing from the folder that it runs in, as
    mutmut's program does not."""
    program = Path(sys.executable).with_name("mutmut")
    if not program.exists():
        raise GateError(NOT_INSTALLED)
    if tests:
        return ran([sys.executable, "-P", "-c", NAMED, json.dumps(tests), *arguments], root)
    return ran([program, *arguments], root)


def pytest(tests: Sequence[str], root: Path) -> tuple[int, str]:
    """Run these tests at root, in mutmut's copy or the repository, as a mutant's process does, with
    no mutant on. What pytest prints goes to a log, so the variable that it reads first turns its
    colour off, in its words for a wrong use of it too, which `--color` does not reach."""
    command = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *tests]
    return ran(command, root, MUTANT_UNDER_TEST=NO_MUTANT, PY_COLORS="0")


def say(text: str) -> None:
    print(f"mutation-gate: {printable(text, KEPT)}", flush=True)


def runs_on(system: str, machine: str) -> bool:
    """Whether the lock installs mutmut on a system, as the marker of its line gives it."""
    return system == "linux" or (system == "darwin" and machine == "arm64")


def settings(root: Path) -> dict[str, Any]:
    """mutmut's settings."""
    written = tomllib.loads((root / "pyproject.toml").read_bytes().decode())
    table: dict[str, Any] = written["tool"]["mutmut"]
    return table


def changed_files(root: Path) -> list[str]:
    """Each file that mutmut changes, by its path from root: every Python file in the folders
    that its settings name."""
    return sorted(
        path.relative_to(root).as_posix()
        for folder in settings(root)["source_paths"]
        for path in (root / folder).rglob("*.py")
    )


def parted(argv: Sequence[str]) -> tuple[Sequence[str], Sequence[str]]:
    """The scripts that a command names, and the tests that it names after TESTS."""
    if TESTS not in argv:
        return argv, ()
    at = argv.index(TESTS)
    if at == 0:
        raise GateError(NO_SCRIPT)
    if not argv[at + 1 :]:
        raise GateError(NO_TEST)
    return argv[:at], argv[at + 1 :]


def chosen(changed: Sequence[str], given: Sequence[str]) -> list[str]:
    """The files to run: the ones given, or every one that mutmut changes."""
    for path in given:
        if path not in changed:
            raise GateError(f"mutmut changes no file {path}")
    files = list(given or changed)
    if not files:
        raise GateError("the gate holds no file")
    return files


def remove(copy: Path) -> None:
    """Remove mutmut's copy, or whatever stands in its place, following no link."""
    kind = kind_of(copy)
    if kind == "folder":
        shutil.rmtree(copy)
    elif kind != "missing":
        copy.unlink()


def pattern(path: str) -> str:
    """What the names of a file's mutants look like: its module, which mutmut names without a
    folder `src` that holds it and without the `.__init__` of a package's own file, then a
    function's, which starts with `x_`, or a method's, which starts with `x` and the letter
    U+01C1."""
    module = path.removeprefix("src/").removesuffix(".py").removesuffix("/__init__")
    return f"{module.replace('/', '.')}.x[_\u01c1]*"


def results(path: str, root: Path) -> dict[str, Any]:
    """What mutmut wrote of a file's mutants, or nothing where it wrote none of it."""
    file = root / COPY / f"{path}.meta"
    written: dict[str, Any] = json.loads(file.read_bytes()) if file.is_file() else {}
    return written


def run(files: Sequence[str], tests: Sequence[str], root: Path, call: Mutmut) -> None:
    """Run mutmut over every mutant of these files, by these tests or by every one, and raise its
    words, without the progress that it writes over itself, where it stops before it has results.
    Where none of the files has a mutant it stops too, once it has written so."""
    status, prints = call(["run", *map(pattern, files)], root, tests)
    if status != 0 and any(results(path, root).get("exit_code_by_key") != {} for path in files):
        words = [line.rpartition("\r")[2] for line in prints.split("\n")]
        raise GateError(f"mutmut stopped with {status} before it had results:\n" + "\n".join(words))


def became(status: int | None) -> str:
    """What became of a mutant that no test caught, by how its process ended."""
    if status is not None and status < 0 and status != STOPPED:
        return f"was stopped by signal {-status}"
    return BECAME.get(status, f"ended with {status}, a result that the gate does not know")


def limit_that_stopped(name: str, written: Mapping[str, Any], root: Path) -> str:
    """The limit that stopped a mutant's process by the signal STOPPED, or nothing where the
    signal did not come as the time limit passed and the process did not send it itself for its
    memory. mutmut keeps the time limit of a process that has ended, and sends the signal to the
    process that has its number by then, which can be a later mutant's; and it reads the time from
    the system's clock, which goes on while the whole run stands still (T343)."""
    if (root / CAUGHT_BY / f"{name}{PAST_BOUND}").is_file():
        return "the tests' memory bound"
    table = settings(root)
    expected, took = written["estimated_durations_by_key"][name], written["durations_by_key"][name]
    limit = (expected + table["timeout_constant"]) * table["timeout_multiplier"]
    if limit - SHORT <= took <= limit + LATE:
        return f"mutmut's time limit, {limit:.1f} s, after {took:.1f} s"
    return ""


def untouched(source: str, lines: Collection[int]) -> list[tuple[int, str]]:
    """Each function of a script, by the line of its `def` and its name, with none of the lines
    on which mutmut made a mutant and no mark with its reason on its `def` line. A function
    inside one that has none either is not named again."""
    text = source.split("\n")
    found = []
    nodes: list[ast.AST] = [ast.parse(source)]
    while nodes:
        node = nodes.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and not any(
            node.lineno <= line <= (node.end_lineno or node.lineno) for line in lines
        ):
            if not MARK.search(text[node.lineno - 1]):
                found.append((node.lineno, node.name))
        else:
            nodes.extend(ast.iter_child_nodes(node))
    return sorted(found)


def judged(path: str, source: str, root: Path, call: Mutmut) -> tuple[list[str], set[str]]:
    """What fails the gate in mutmut's results for a file that held this source, once it has said
    how many mutants the file has and which of them a limit stopped, and each test that caught a
    mutant."""
    written = results(path, root)
    if not written:
        return [f"mutmut wrote no results for {path}"], set()
    ended = written["exit_code_by_key"]
    say(f"mutants of {path}: {len(ended)}")
    problems, uncaught, tests = [], [], set()
    for name, status in ended.items():
        named = root / CAUGHT_BY / name
        limit = limit_that_stopped(name, written, root) if status == STOPPED else ""
        if limit:
            say(f"{name} was stopped by {limit}")
        elif status != FAILED:
            uncaught.append(name)
        elif named.is_file() and named.stat().st_size:
            tests.add(named.read_bytes().decode())
        else:
            problems.append(
                f"{name} was caught by a test that tests/conftest.py did not name, so the gate"
                " cannot tell whether that test also fails with no mutant on"
            )

    def shown(name: str) -> str:
        return f"{name} {became(ended[name])}\n{call(['show', name], root, ())[1]}"

    # mutmut starts a Python to show each change, so they are read all at once.
    with ThreadPoolExecutor() as pool:
        problems += pool.map(shown, uncaught)
    lines = {span[0] for span in written["source_span_by_key"].values()}
    problems += [
        f"{path}:{line}: mutmut makes no mutant of {name}, and its def line gives no reason as"
        f" '{FORM}'"
        for line, name in untouched(source, lines)
    ]
    return problems, tests


def run_again(tests: Sequence[str], copy: Path, call: Pytest) -> list[str]:
    """What fails the gate where a test that caught a mutant also fails with no mutant on. Each
    runs twice for each processor, all at once, so that one that fails by itself on a busy
    machine shows it, and in both orders, so that one that needs a certain test before it, or
    that another of them spoils, does too."""
    say(f"tests that caught a mutant: {len(tests)}, which run again with no mutant on")
    orders = [tests, tests[::-1]] * cpu_count()
    with ThreadPoolExecutor(len(orders)) as pool:
        ended = list(pool.map(lambda order: call(order, copy), orders))
    failed = [prints for status, prints in ended if status != 0]
    return [
        f"a test that caught a mutant also fails with no mutant on, in {len(failed)} of"
        f" {len(ended)} runs, so what it caught may have survived. What pytest printed in the"
        f" first of them:\n{prints}"
        for prints in failed[:1]
    ]


def altered(root: Path, tracked: Sequence[str], changed: Sequence[str]) -> list[str]:
    """Each tracked file that mutmut does not change and that its copy holds otherwise."""
    return [
        path
        for path in tracked
        if path not in changed
        and in_working_tree(root, path, {}) != in_working_tree(root / COPY, path, {})
    ]


def gate(
    root: Path, given: Sequence[str], named: Sequence[str], call: Mutmut, call_pytest: Pytest
) -> list[str]:
    """What fails the gate, over the files given or over every one that it holds, by the tests
    named or by every one, in a clone that no other run of the gate uses until this one ends."""
    if not runs_on(sys.platform, platform.machine()):
        raise GateError(NOT_HERE)
    if not (root / ".git").is_dir():
        raise GateError(NO_CLONE)
    # Windows, where the gate has stopped by now, has no such module.
    import fcntl

    clone = os.open(root / ".git", os.O_RDONLY)
    try:
        try:
            fcntl.flock(clone, fcntl.LOCK_EX | fcntl.LOCK_NB)  # type: ignore[attr-defined,unused-ignore]
        except BlockingIOError as error:
            raise GateError(IN_USE) from error
        return problems_of(root, given, named, call, call_pytest)
    finally:
        os.close(clone)


def problems_of(
    root: Path, given: Sequence[str], named: Sequence[str], call: Mutmut, call_pytest: Pytest
) -> list[str]:
    """What fails the gate in a clone that it holds."""
    changed = changed_files(root)
    files = chosen(changed, given)
    tracked = [entry.path for entry in tracked_entries(root)]
    test_files = [path for path in tracked if Path(path).name.startswith("test_")]
    for test in named:
        if test.partition("::")[0] not in test_files:
            raise GateError(
                f"{TESTS} names {test}, which is in no test file that git tracks: give it"
                f" {ASKED_FOR}"
            )
    # mutmut would stop with a traceback of its own on one that pytest does not run, or run the
    # other names without it.
    added = settings(root).get("pytest_add_cli_args", [])
    for test in named:
        status, prints = call_pytest(["--collect-only", *added, test], root)
        if status != 0:
            raise GateError(
                f"pytest does not find {test}, cannot read its file, or leaves it out by the"
                f" settings in pyproject.toml:\n{prints}"
            )
    say(f"mutmut runs over {', '.join(files)}, which can take minutes")
    sources = {path: (root / path).read_bytes() for path in changed}
    remove(root / COPY)
    try:
        (root / CAUGHT_BY).mkdir(parents=True)
        run(files, named, root, call)
        problems, tests = [], set()
        for path in files:
            found, caught = judged(path, sources[path].decode(), root, call)
            problems += found
            tests |= caught
        if tests:
            problems += run_again(sorted(tests), root / COPY, call_pytest)
        problems += [
            f"{path} changed while the gate ran, so the results are those of another text: run"
            " the gate again"
            for path, source in sources.items()
            if in_working_tree(root, path, {}) != ("file", source)
        ]
        return problems + [
            f"{path} differs in mutmut's copy from the repository's own: a test or a mutant wrote"
            " there, which can change what every later mutant's tests read, or the repository's"
            " own changed while the gate ran"
            for path in altered(root, tracked, changed)
        ]
    finally:
        remove(root / COPY)


def main(argv: Sequence[str], call: Mutmut = mutmut, call_pytest: Pytest = pytest) -> int:
    try:
        given, named = parted(argv)
        problems = gate(Path.cwd(), given, named, call, call_pytest)
    except (GateError, UnlistedError) as error:
        problems = [str(error)]
    for problem in problems:
        say(problem)
    if problems:
        return 1
    if named:
        say(
            f"these tests caught each mutant: {', '.join(named)}. This pass does not stand in for"
            " CI's gate, which runs every test"
        )
    else:
        say("a test caught each mutant")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
