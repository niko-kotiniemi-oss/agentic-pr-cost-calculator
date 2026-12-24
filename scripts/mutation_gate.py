"""Run mutmut over the scripts, and fail on each mutant that no test caught.

R330 in `project-standards`, design decision 28 of `add-pr-cost-calculator`, DR-335 and DR-339
give what it does. A mutant is a script with one small fault that mutmut put into it, which a
test catches by failing on it or by running past mutmut's time limit. `mutmut run` exits with 0
whatever its mutants did, so this script reads the results that it wrote for each file and
decides. It fails on each of these, and names it:

- a mutant that no test caught, with what became of it and the change that it makes;
- a test that caught a mutant and also fails with no mutant on, once the gate runs each such
  test again, since what it caught may have survived;
- a function in which mutmut made no mutant and whose `def` line gives no reason as
  `# pragma: no mutate - REASON`;
- a tracked file that a test or a mutant changed in `mutants/`, the copy of the repository in
  which mutmut runs the tests, and a script that changed in the repository while the gate ran.

It names the mutants that the time limit stopped too, without failing on them. It removes that
copy before the run, so that it reads no earlier run's results, and again when it ends.

Usage: python scripts/mutation_gate.py [FILE ...]

Run it at the repository's root, with the scripts to run, such as `scripts/wording.py`, or
with none for every one that it holds. It needs the mutmut and the pytest that the lock
installs, on Linux and on a Mac with Apple silicon alone (DR-334), and imports the standard
library only. Exit 0 when a test caught each mutant, and 1, naming what it found, when not or
when it did not run.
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
from collections.abc import Callable, Collection, Sequence
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import cpu_count
from pathlib import Path

from conventions import UnlistedError, in_working_tree, kind_of, printable, tracked_entries

# Each file that mutmut changes and that the gate does not hold yet, with the task of the
# change `add-pr-cost-calculator` that brings it (DR-339).
LATER = {
    "scripts/base_checks.py": "1.67",
    "scripts/conventions.py": "1.68",
    "scripts/install_shellcheck.py": "1.67",
    "scripts/renovate_watch.py": "1.68",
    "scripts/rewording.py": "1.67",
    "scripts/risk_register.py": "1.67",
    "scripts/spec_form.py": "1.68",
    "scripts/sweep_evidence.py": "1.66",
    "scripts/windows_line_endings.py": "1.66",
}
# Where mutmut copies the repository, runs the tests and writes its results, and the folder in
# it where `tests/conftest.py` names the test that caught each mutant, in a file of the mutant's
# name, once the gate has made that folder.
COPY = "mutants"
CAUGHT_BY = f"{COPY}/caught-by"
# What a process is given in the place of a mutant's name to run the tests as a mutant's does,
# with every script as it is: no mutant has this name.
NO_MUTANT = "none__mutmut_0"
# What a mutant's process exits with where a test caught the mutant: pytest's status for a
# test that failed, and the signal SIGXCPU, by which mutmut stops tests that run past its time
# limit, and the tests' own memory bound a mutant that takes memory without end (DR-336).
FAILED = 1
STOPPED = -24
# What became of a mutant whose process exited with another status that mutmut knows. mutmut
# itself counts pytest's internal error as caught (DR-335).
BECAME = {
    None: "was left unchecked",
    0: "survived the tests that reach it",
    2: "was interrupted",
    3: "ended with pytest's internal error",
    5: "was reached by no test",
    33: "was reached by no test",
    34: "was skipped",
    35: "was found suspicious by mutmut",
    37: "was caught by a type check",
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
# What a line of the gate's own keeps of a text beside printable ASCII.
KEPT = " \n"

# Runs mutmut, or pytest, with these arguments at a folder, and gives its exit status and what it
# printed.
Call = Callable[[Sequence[str], Path], tuple[int, str]]


class GateError(Exception):
    """Raised, with its reason, where the gate stops before it has results to read."""


def ran(command: Sequence[str | Path], root: Path, **variables: str) -> tuple[int, str]:
    """Run a command at root, with these variables beside this process's own. pytest makes its
    temporary folders in one that goes when the command ends, rather than beside those of a
    person's own runs, which it would remove (DR-336)."""
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run(
            command,
            cwd=root,
            env={**os.environ, "PYTEST_DEBUG_TEMPROOT": folder, **variables},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    return done.returncode, done.stdout.decode(errors="replace")


def mutmut(arguments: Sequence[str], root: Path) -> tuple[int, str]:
    """Run the mutmut that stands beside this Python, where the lock installs it."""
    program = Path(sys.executable).with_name("mutmut")
    if not program.exists():
        raise GateError(NOT_INSTALLED)
    return ran([program, *arguments], root)


def pytest(tests: Sequence[str], copy: Path) -> tuple[int, str]:
    """Run these tests in mutmut's copy as a mutant's process does, with no mutant on."""
    command = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *tests]
    return ran(command, copy, MUTANT_UNDER_TEST=NO_MUTANT)


def say(text: str) -> None:
    print(f"mutation-gate: {printable(text, KEPT)}", flush=True)


def runs_on(system: str, machine: str) -> bool:
    """Whether the lock installs mutmut on a system, as the marker of its line gives it."""
    return system == "linux" or (system == "darwin" and machine == "arm64")


def changed_files(root: Path) -> list[str]:
    """Each file that mutmut changes, by its path from root: every Python file in the folders
    that its settings name."""
    settings = tomllib.loads((root / "pyproject.toml").read_bytes().decode())
    return sorted(
        path.relative_to(root).as_posix()
        for folder in settings["tool"]["mutmut"]["source_paths"]
        for path in (root / folder).rglob("*.py")
    )


def chosen(changed: Sequence[str], given: Sequence[str]) -> list[str]:
    """The files to run: the ones given, or every one that the gate holds."""
    for path in given:
        if path not in changed:
            raise GateError(f"mutmut changes no file {path}")
    files = list(given) or [path for path in changed if path not in LATER]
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


def run(files: Sequence[str], root: Path, call: Call) -> None:
    """Run mutmut over every mutant of these files, and raise its words, without the progress
    that it writes over itself, where it stops before it has results."""
    patterns = [f"{path.removesuffix('.py').replace('/', '.')}.*" for path in files]
    status, prints = call(["run", *patterns], root)
    if status != 0:
        words = [line.rpartition("\r")[2] for line in prints.split("\n")]
        raise GateError(f"mutmut stopped with {status} before it had results:\n" + "\n".join(words))


def became(status: int | None) -> str:
    """What became of a mutant that no test caught, by how its process ended."""
    if status is not None and status < 0:
        return f"was stopped by signal {-status}"
    return BECAME.get(status, f"ended with {status}, a result that the gate does not know")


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


def judged(path: str, source: str, root: Path, call: Call) -> tuple[list[str], set[str]]:
    """What fails the gate in mutmut's results for a file that held this source, once it has said
    how many mutants the file has and which of them ran out of time, and each test that caught a
    mutant."""
    results = root / COPY / f"{path}.meta"
    if not results.is_file():
        return [f"mutmut wrote no results for {path}"], set()
    written = json.loads(results.read_bytes())
    say(f"mutants of {path}: {len(written['exit_code_by_key'])}")
    problems, tests = [], set()
    for name, status in written["exit_code_by_key"].items():
        named = root / CAUGHT_BY / name
        if status == STOPPED:
            say(
                f"{name} was stopped by mutmut's time limit, or by the tests' memory bound, after"
                f" {written['durations_by_key'][name]:.1f} s, where mutmut expected"
                f" {written['estimated_durations_by_key'][name]:.1f} s"
            )
        elif status != FAILED:
            problems.append(f"{name} {became(status)}\n{call(['show', name], root)[1]}")
        elif named.is_file() and named.stat().st_size:
            tests.add(named.read_bytes().decode())
        else:
            problems.append(
                f"{name} was caught by a test that tests/conftest.py did not name, so the gate"
                " cannot tell whether that test also fails with no mutant on"
            )
    lines = {span[0] for span in written["source_span_by_key"].values()}
    problems += [
        f"{path}:{line}: mutmut makes no mutant of {name}, and its def line gives no reason as"
        f" '{FORM}'"
        for line, name in untouched(source, lines)
    ]
    return problems, tests


def run_again(tests: Sequence[str], copy: Path, call: Call) -> list[str]:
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


def gate(root: Path, given: Sequence[str], call: Call, call_pytest: Call) -> list[str]:
    """What fails the gate, over the files given or over every one that it holds."""
    if not runs_on(sys.platform, platform.machine()):
        raise GateError(NOT_HERE)
    if not (root / ".git").is_dir():
        raise GateError(NO_CLONE)
    changed = changed_files(root)
    files = chosen(changed, given)
    tracked = [entry.path for entry in tracked_entries(root)]
    for path in changed:
        if path in LATER:
            say(f"{path} is not held yet: task {LATER[path]} of add-pr-cost-calculator brings it")
    say(f"mutmut runs over {', '.join(files)}, which can take minutes")
    sources = {path: (root / path).read_bytes() for path in changed}
    remove(root / COPY)
    try:
        (root / CAUGHT_BY).mkdir(parents=True)
        run(files, root, call)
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


def main(argv: Sequence[str], call: Call = mutmut, call_pytest: Call = pytest) -> int:
    try:
        problems = gate(Path.cwd(), argv, call, call_pytest)
    except (GateError, UnlistedError) as error:
        problems = [str(error)]
    for problem in problems:
        say(problem)
    if problems:
        return 1
    say("a test caught each mutant")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
